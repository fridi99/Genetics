#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <vector>
#include <cmath>
#include <random>
#include <algorithm>
#include <omp.h>

namespace py = pybind11;

struct Edge {
    double x1, y1, x2, y2, dx, dy;
};

struct ObstacleData {
    double min_x, max_x, min_y, max_y;
    std::vector<Edge> edges;
};

// Convert python obstacles into ObstacleData
std::vector<ObstacleData> prepare_obstacles(const std::vector<std::vector<std::pair<double, double>>>& py_obstacles) {
    std::vector<ObstacleData> obstacles;
    obstacles.reserve(py_obstacles.size());

    for (const auto& raw_verts : py_obstacles) {
        if (raw_verts.empty()) continue;
        ObstacleData obs;
        obs.min_x = obs.max_x = raw_verts[0].first;
        obs.min_y = obs.max_y = raw_verts[0].second;

        for (const auto& p : raw_verts) {
            obs.min_x = std::min(obs.min_x, p.first);
            obs.max_x = std::max(obs.max_x, p.first);
            obs.min_y = std::min(obs.min_y, p.second);
            obs.max_y = std::max(obs.max_y, p.second);
        }

        size_t n = raw_verts.size();
        obs.edges.reserve(n);
        for (size_t i = 0; i < n; ++i) {
            size_t prev = (i == 0) ? n - 1 : i - 1;
            double x1 = raw_verts[prev].first, y1 = raw_verts[prev].second;
            double x2 = raw_verts[i].first,    y2 = raw_verts[i].second;
            obs.edges.push_back({x1, y1, x2, y2, x2 - x1, y2 - y1});
        }
        obstacles.push_back(obs);
    }
    return obstacles;
}

inline bool collision_check_edge(double x1, double y1, double x2, double y2, double dx1, double dy1, const Edge& e) {
    double cp1 = dx1 * (e.y1 - y1) - dy1 * (e.x1 - x1);
    double cp2 = dx1 * (e.y2 - y1) - dy1 * (e.x2 - x1);
    if (cp1 * cp2 > 0) return false;

    double cp3 = e.dx * (y1 - e.y1) - e.dy * (x1 - e.x1);
    double cp4 = e.dx * (y2 - e.y1) - e.dy * (x2 - e.x1);
    return (cp3 * cp4 <= 0);
}

inline int segment_collides(double x1, double y1, double x2, double y2, const std::vector<ObstacleData>& obstacles) {
    double seg_min_x = std::min(x1, x2);
    double seg_max_x = std::max(x1, x2);
    double seg_min_y = std::min(y1, y2);
    double seg_max_y = std::max(y1, y2);
    double dx1 = x2 - x1, dy1 = y2 - y1;

    for (const auto& obs : obstacles) {
        if (seg_max_x < obs.min_x || seg_min_x > obs.max_x ||
            seg_max_y < obs.min_y || seg_min_y > obs.max_y) {
            continue;
        }
        for (const auto& edge : obs.edges) {
            if (collision_check_edge(x1, y1, x2, y2, dx1, dy1, edge)) {
                return 1;
            }
        }
    }
    return 0;
}

double compute_path_fitness(const std::vector<std::pair<double, double>>& path_verts,
                            const std::vector<ObstacleData>& obstacles,
                            double collision_weight,
                            double length_weight,
                            double smoothness_weight) {
    size_t n = path_verts.size();
    if (n < 2) return 0.0;

    int collisions = 0;
    double length = 0.0;
    for (size_t i = 0; i < n - 1; ++i) {
        double x1 = path_verts[i].first,     y1 = path_verts[i].second;
        double x2 = path_verts[i + 1].first, y2 = path_verts[i + 1].second;
        collisions += segment_collides(x1, y1, x2, y2, obstacles);
        double dx = x2 - x1, dy = y2 - y1;
        length += std::sqrt(dx * dx + dy * dy);
    }

    double jitter = 0.0;
    for (size_t i = 0; i < n - 2; ++i) {
        double v1x = path_verts[i + 1].first - path_verts[i].first;
        double v1y = path_verts[i + 1].second - path_verts[i].second;
        double v2x = path_verts[i + 2].first - path_verts[i + 1].first;
        double v2y = path_verts[i + 2].second - path_verts[i + 1].second;
        double dot = v1x * v2x + v1y * v2y;
        double norm1 = std::sqrt(v1x * v1x + v1y * v1y);
        double norm2 = std::sqrt(v2x * v2x + v2y * v2y);
        double denom = norm1 * norm2;
        if (denom > 1e-9) {
            double val = dot / denom;
            val = std::max(-1.0, std::min(1.0, val));
            double angle = std::acos(val);
            jitter += angle * angle;
        }
    }

    return collision_weight * collisions + length_weight * length + smoothness_weight * jitter;
}

std::vector<double> compute_detailed_breakdown(const std::vector<std::pair<double, double>>& path_verts,
                                               const std::vector<ObstacleData>& obstacles,
                                               double collision_weight,
                                               double length_weight,
                                               double smoothness_weight) {
    size_t n = path_verts.size();
    int col_var = 0;
    double len_var = 0.0;
    for (size_t i = 0; i < n - 1; ++i) {
        double x1 = path_verts[i].first,     y1 = path_verts[i].second;
        double x2 = path_verts[i + 1].first, y2 = path_verts[i + 1].second;
        col_var += segment_collides(x1, y1, x2, y2, obstacles);
        double dx = x2 - x1, dy = y2 - y1;
        len_var += std::sqrt(dx * dx + dy * dy);
    }
    double smooth_var = 0.0;
    for (size_t i = 0; i < n - 2; ++i) {
        double v1x = path_verts[i + 1].first - path_verts[i].first;
        double v1y = path_verts[i + 1].second - path_verts[i].second;
        double v2x = path_verts[i + 2].first - path_verts[i + 1].first;
        double v2y = path_verts[i + 2].second - path_verts[i + 1].second;
        double dot = v1x * v2x + v1y * v2y;
        double norm1 = std::sqrt(v1x * v1x + v1y * v1y);
        double norm2 = std::sqrt(v2x * v2x + v2y * v2y);
        double denom = norm1 * norm2;
        if (denom > 1e-9) {
            double val = dot / denom;
            val = std::max(-1.0, std::min(1.0, val));
            double angle = std::acos(val);
            smooth_var += angle * angle;
        }
    }
    return {collision_weight * col_var, length_weight * len_var, smoothness_weight * smooth_var};
}

// Full detailed evaluation matching Evolution.py: (total_fitness, [collision_res, length_res, smoothness_res], fitness_list)
std::tuple<double, std::vector<double>, std::vector<double>>
evaluate_path_detailed(const std::vector<std::pair<double, double>>& path_verts,
                       const std::vector<std::vector<std::pair<double, double>>>& py_obstacles,
                       double collision_weight = 50.0,
                       double length_weight = 1.0,
                       double smoothness_weight = 1.0) {
    auto obstacles = prepare_obstacles(py_obstacles);
    size_t n = path_verts.size();

    int col_var = 0;
    std::vector<double> col_list;
    col_list.reserve(n > 0 ? n - 1 : 0);
    double len_var = 0.0;
    std::vector<double> len_list;
    len_list.reserve(n > 0 ? n - 1 : 0);

    for (size_t i = 0; i < n - 1; ++i) {
        double x1 = path_verts[i].first,     y1 = path_verts[i].second;
        double x2 = path_verts[i + 1].first, y2 = path_verts[i + 1].second;
        int hit = segment_collides(x1, y1, x2, y2, obstacles);
        col_var += hit;
        col_list.push_back(hit * collision_weight);

        double dx = x2 - x1, dy = y2 - y1;
        double seg_len = std::sqrt(dx * dx + dy * dy);
        len_var += seg_len;
        len_list.push_back(seg_len * length_weight);
    }

    double smooth_var = 0.0;
    std::vector<double> smooth_list;
    smooth_list.reserve(n > 1 ? n - 2 : 0);

    for (size_t i = 0; i < n - 2; ++i) {
        double v1x = path_verts[i + 1].first - path_verts[i].first;
        double v1y = path_verts[i + 1].second - path_verts[i].second;
        double v2x = path_verts[i + 2].first - path_verts[i + 1].first;
        double v2y = path_verts[i + 2].second - path_verts[i + 1].second;
        double dot = v1x * v2x + v1y * v2y;
        double norm1 = std::sqrt(v1x * v1x + v1y * v1y);
        double norm2 = std::sqrt(v2x * v2x + v2y * v2y);
        double denom = norm1 * norm2;
        double ang_sq = 0.0;
        if (denom > 1e-9) {
            double val = dot / denom;
            val = std::max(-1.0, std::min(1.0, val));
            double angle = std::acos(val);
            ang_sq = angle * angle;
        }
        smooth_var += ang_sq;
        smooth_list.push_back(ang_sq * smoothness_weight);
    }

    double col_res = collision_weight * col_var;
    double len_res = length_weight * len_var;
    double smooth_res = smoothness_weight * smooth_var;
    double total_res = col_res + len_res + smooth_res;

    size_t max_len = std::max(col_list.size(), std::max(len_list.size(), smooth_list.size()));
    std::vector<double> fitness_list(max_len, 0.0);
    for (size_t i = 0; i < col_list.size(); ++i) fitness_list[i] += col_list[i];
    for (size_t i = 0; i < len_list.size(); ++i) fitness_list[i] += len_list[i];
    for (size_t i = 0; i < smooth_list.size(); ++i) fitness_list[i] += smooth_list[i];

    return {total_res, {col_res, len_res, smooth_res}, fitness_list};
}

// 1. Single path fitness
double evaluate_path(const std::vector<std::pair<double, double>>& path_verts,
                     const std::vector<std::vector<std::pair<double, double>>>& py_obstacles,
                     double collision_weight = 50.0,
                     double length_weight = 1.0,
                     double smoothness_weight = 1.0) {
    auto obstacles = prepare_obstacles(py_obstacles);
    return compute_path_fitness(path_verts, obstacles, collision_weight, length_weight, smoothness_weight);
}

// 2. Batch paths fitness (Parallelized across CPU cores!)
std::vector<double> evaluate_paths(const std::vector<std::vector<std::pair<double, double>>>& paths,
                                   const std::vector<std::vector<std::pair<double, double>>>& py_obstacles,
                                   double collision_weight = 50.0,
                                   double length_weight = 1.0,
                                   double smoothness_weight = 1.0) {
    auto obstacles = prepare_obstacles(py_obstacles);
    size_t num_paths = paths.size();
    std::vector<double> results(num_paths, 0.0);

    #pragma omp parallel for schedule(dynamic, 64)
    for (size_t i = 0; i < num_paths; ++i) {
        results[i] = compute_path_fitness(paths[i], obstacles, collision_weight, length_weight, smoothness_weight);
    }

    return results;
}

// 3. Evolve path vertices in C++
std::vector<std::pair<double, double>> evolve_path(const std::vector<std::pair<double, double>>& seed_verts,
                                                   double factor,
                                                   std::pair<double, double> goal,
                                                   unsigned int seed = 0) {
    if (seed_verts.empty()) return {};

    static thread_local std::mt19937 rng(seed != 0 ? seed : std::random_device{}());
    std::uniform_int_distribution<int> rand_dist(-100, 100);

    std::vector<std::pair<double, double>> evolved;
    evolved.reserve(seed_verts.size());

    std::pair<double, double> tvert = seed_verts[0];
    evolved.push_back(tvert);

    for (size_t i = 1; i < seed_verts.size(); ++i) {
        const auto& vert = seed_verts[i];
        double dx = vert.first - tvert.first;
        double dy = vert.second - tvert.second;
        double angle = std::atan2(dy, dx);
        double dist = std::sqrt(dx * dx + dy * dy);

        double delta_angle = (double)rand_dist(rng) / (4.0 * (factor + 4.0));
        angle += delta_angle;

        std::pair<double, double> newvert = {
            tvert.first + std::cos(angle) * dist,
            tvert.second + std::sin(angle) * dist
        };
        tvert = vert;
        evolved.push_back(newvert);
    }

    evolved.back() = goal;
    return evolved;
}

// 4. Complete generation step: mutate, evaluate in parallel, sort, and return top 'keep' with breakdown
std::vector<std::tuple<std::vector<std::pair<double, double>>, double, std::vector<double>>>
fast_evolve_step(const std::vector<std::vector<std::pair<double, double>>>& seed_paths,
                 int repop,
                 int keep,
                 std::pair<double, double> goal,
                 const std::vector<std::vector<std::pair<double, double>>>& py_obstacles,
                 double collision_weight = 50.0,
                 double length_weight = 1.0,
                 double smoothness_weight = 1.0,
                 double factor = 1.0) {
    auto obstacles = prepare_obstacles(py_obstacles);

    size_t num_seeds = seed_paths.size();
    size_t total_children = num_seeds * repop;
    size_t total_candidates = num_seeds + total_children;

    std::vector<std::vector<std::pair<double, double>>> all_candidates(total_candidates);

    // Retain seed paths (elitism)
    for (size_t s = 0; s < num_seeds; ++s) {
        all_candidates[s] = seed_paths[s];
    }

    #pragma omp parallel
    {
        std::random_device rd;
        std::mt19937 thread_rng(rd() + omp_get_thread_num() * 1000);
        std::uniform_int_distribution<int> rand_dist(-100, 100);

        #pragma omp for
        for (size_t s = 0; s < num_seeds; ++s) {
            const auto& seed = seed_paths[s];
            for (int r = 0; r < repop; ++r) {
                double f = (r + 1.0) * factor;
                size_t child_idx = num_seeds + s * repop + r;

                std::vector<std::pair<double, double>> child;
                child.reserve(seed.size());
                auto tvert = seed[0];
                child.push_back(tvert);

                for (size_t i = 1; i < seed.size(); ++i) {
                    const auto& vert = seed[i];
                    double dx = vert.first - tvert.first;
                    double dy = vert.second - tvert.second;
                    double angle = std::atan2(dy, dx);
                    double dist = std::sqrt(dx * dx + dy * dy);

                    double delta = (double)rand_dist(thread_rng) / (4.0 * (f + 4.0));
                    angle += delta;

                    child.push_back({
                        tvert.first + std::cos(angle) * dist,
                        tvert.second + std::sin(angle) * dist
                    });
                    tvert = vert;
                }
                child.back() = goal;
                all_candidates[child_idx] = std::move(child);
            }
        }
    }

    std::vector<std::pair<double, size_t>> ranking(total_candidates);

    #pragma omp parallel for schedule(dynamic, 64)
    for (size_t i = 0; i < total_candidates; ++i) {
        double score = compute_path_fitness(all_candidates[i], obstacles, collision_weight, length_weight, smoothness_weight);
        ranking[i] = {score, i};
    }

    std::sort(ranking.begin(), ranking.end(), [](const auto& a, const auto& b) {
        return a.first < b.first;
    });

    size_t out_count = std::min((size_t)keep, total_candidates);
    std::vector<std::tuple<std::vector<std::pair<double, double>>, double, std::vector<double>>> results;
    results.reserve(out_count);

    for (size_t k = 0; k < out_count; ++k) {
        size_t idx = ranking[k].second;
        double score = ranking[k].first;
        auto indiv = compute_detailed_breakdown(all_candidates[idx], obstacles, collision_weight, length_weight, smoothness_weight);
        results.push_back({std::move(all_candidates[idx]), score, indiv});
    }

    return results;
}

PYBIND11_MODULE(fast_genetics, m) {
    m.doc() = "High-performance C++ engine for genetic pathfinding with OpenMP parallelism";

    m.def("evaluate_path", &evaluate_path,
          py::arg("path_verts"),
          py::arg("obstacles"),
          py::arg("collision_weight") = 50.0,
          py::arg("length_weight") = 1.0,
          py::arg("smoothness_weight") = 1.0,
          "Calculates scalar fitness for a single path");

    m.def("evaluate_path_detailed", &evaluate_path_detailed,
          py::arg("path_verts"),
          py::arg("obstacles"),
          py::arg("collision_weight") = 50.0,
          py::arg("length_weight") = 1.0,
          py::arg("smoothness_weight") = 1.0,
          "Returns (total_fitness, [collision_res, length_res, smoothness_res], fitness_list)");

    m.def("evaluate_paths", &evaluate_paths,
          py::arg("paths"),
          py::arg("obstacles"),
          py::arg("collision_weight") = 50.0,
          py::arg("length_weight") = 1.0,
          py::arg("smoothness_weight") = 1.0,
          "Calculates fitness for a batch of paths in parallel (OpenMP)");

    m.def("evolve_path", &evolve_path,
          py::arg("seed_verts"),
          py::arg("factor"),
          py::arg("goal"),
          py::arg("seed") = 0,
          "Mutates path vertices in C++");

    m.def("fast_evolve_step", &fast_evolve_step,
          py::arg("seed_paths"),
          py::arg("repop"),
          py::arg("keep"),
          py::arg("goal"),
          py::arg("obstacles"),
          py::arg("collision_weight") = 50.0,
          py::arg("length_weight") = 1.0,
          py::arg("smoothness_weight") = 1.0,
          py::arg("factor") = 1.0,
          "Executes full generation mutation and evaluation in parallel, returning top keep paths");
}
