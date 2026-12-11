import random
import math


from misc import *
import numpy as np

from scr.Performance import PerfTracker

try:
    import fast_genetics
    USE_FAST_GENETICS = True
except ImportError:
    USE_FAST_GENETICS = False


class EvolutionManager:
    """
    The EvolutionManager Class handles the genepool and selection.
    The usual workflow involves initializing the EvoMngr with an environment and generating and inital
    genepool using generate_pool.

    generate_pool generates a number of random path_genes instances, and keeps the best n, given as an argument

    following that step, the evolve function generates a number of children for each survivor from
    the previous generation, again keeping only the best couple.
    The EvoMngr saves the best candidate from each generation in pastwinners.

    """
    def __init__(self, env, use_cpp = True):
        self.genepool = []
        self.env = env
        self.pastwinners = []
        self.pathlist = []
        self.generation = 0
        self.PerTrck = PerfTracker()
        self.use_cpp = use_cpp and USE_FAST_GENETICS


    def generate_pool(self, pop = 100, keep = 10):
        self.genepool = []
        self.generation = 1
        while len(self.genepool) < pop:
            for i in range(3):
                generator = path_genes(self.env)
                path = generator.generate_path(offset=i-1)
                self.genepool.append([path, path.tot_fittness, path.indiv_fit])

        self.genepool.sort(key=lambda x:x[1])
        self.genepool = self.genepool[0:keep]
        self.pastwinners.append(self.genepool[0])
        self.pathlist = [elem[0] for elem in self.genepool]
        self.PerTrck.log(self)
        return self.genepool

    def evolve(self, repop, keep, factor = 1):
        self.generation += 1

        if self.use_cpp:
            seed_paths = [[(v.x, v.y) for v in elem[0].path.vertices] for elem in self.genepool]
            obs_coords = [[(v.x, v.y) for v in o.vertices] for o in self.env.obstacles]
            goal = (float(self.env.goal[0]), float(self.env.goal[1]))

            top_scored = fast_genetics.fast_evolve_step(
                seed_paths, repop, keep, goal, obs_coords, 50.0, 1.0, 1.0, float(factor)
            )

            new_genepool = []
            for coords, score, indiv in top_scored:
                p = path_genes(self.env)
                p.path = Path([Vector(c) for c in coords])
                p.tot_fittness = score
                p.indiv_fit = indiv
                p.fitlist = []
                p.factor = factor
                new_genepool.append([p, score, indiv])

            self.genepool = new_genepool
            self.pathlist = [elem[0] for elem in self.genepool]
            self.pastwinners.append(self.genepool[0])
            self.PerTrck.log(self)
            return

        tpool = []
        for elem in self.genepool:
            for i in range(repop):
                #newpath = elem[0].smart_mutation(1)
                newpath = elem[0].evolve_path((i+1)*factor)
                tpool.append([newpath, newpath.tot_fittness, newpath.indiv_fit])
        for elem in tpool:
            self.genepool.append(elem)
        self.genepool.sort(key=lambda x: x[1])
        self.genepool = self.genepool[0:keep]
        self.pathlist = [elem[0] for elem in self.genepool]
        self.pastwinners.append(self.genepool[0])
        self.PerTrck.log(self)
        return


class path_genes:
    def __init__(self, environment):
        self.chromosomes = []
        self.env = environment
        self.start = Vector(environment.start)
        self.goal = Vector(environment.goal)
        self.path = Path()
        self.tot_fitness = 0
        self.indiv_fit = []
        self.fitlist = []
        self.factor = 1

    def angle_to_goal(self, vec):
        vec = vec
        vec2 = self.goal
        difvec = Vector([vec2.x - vec.x, vec2.y - vec.y])
        angle = math.atan2(difvec.y, difvec.x)
        return angle

    def offset(self, vec, angle, dist = 5):
        return Vector([vec.x + dist * math.cos(angle), vec.y + dist * math.sin(angle)])

    def generate_path(self, offset = 0):
        self.path.append(self.start)
        vec = self.start
        counter = 0
        while(dist(Vector([self.path.vertices[-1].x - self.goal.x, self.path.vertices[-1].y - self.goal.y])) > 10):
            counter += 1
            if counter > 100:
                break
            rangle = max(-math.pi, min(self.angle_to_goal(vec) + random.randrange(-120, 120 , 1)/100 + (offset*5)/(counter+5), math.pi))
            self.chromosomes.append(rangle)
            vec = self.offset(vec, rangle, 5)
            self.path.append(vec)
        self.path.append(self.goal)
        self.tot_fittness, self.indiv_fit, self.fitlist = path_fitness(self.path, self.env)
        return self

    def evolve_path(self, factor):
        evolved_verts = []
        for vert in self.path.vertices:
            if len(evolved_verts) == 0:
                tvert = vert
                evolved_verts.append(vert)
                continue

            dir_vert = Line(vert, tvert)
            angle = dir_vert.get_angle()
            dist = dir_vert.get_dist()
            angle = angle + random.randrange(-100, 100, 1) /(4 * (factor + 4))
            newvert = Vector([tvert.x + math.cos(angle) * dist, tvert.y + math.sin(angle) * dist])
            tvert = vert

            evolved_verts.append(newvert)
        evolved_verts[-1] = Vector(self.env.goal)
        evolved_path = path_genes(self.env)
        evolved_path.path = Path(evolved_verts)
        evolved_path.tot_fittness, evolved_path.indiv_fit, evolved_path.fitlist = path_fitness(evolved_path.path, evolved_path.env)
        evolved_path.factor = factor
        return evolved_path

    def smart_mutation(self, factor):
        """not working just yet"""
        ref = max(self.fitlist)
        evolved_verts = []
        for ite, vert in enumerate(self.path.vertices):
            if len(evolved_verts) == 0:
                tvert = vert
                evolved_verts.append(vert)
                continue

            dir_vert = Line(vert, tvert)
            angle = dir_vert.get_angle()
            dist = dir_vert.get_dist()
            if len(self.indiv_fit) >= ite:
                angle = angle + (random.randrange(-100, 100, 1)/100 * self.fitlist[ite]/ref)
            else:
                angle = angle + random.randrange(-100, 100, 1)/100
            newvert = Vector([tvert.x + math.cos(angle) * dist, tvert.y + math.sin(angle) * dist])
            tvert = vert

            evolved_verts.append(newvert)
        evolved_verts[-1] = Vector(self.env.goal)
        evolved_path = path_genes(self.env)
        evolved_path.path = Path(evolved_verts)
        evolved_path.tot_fittness, evolved_path.indiv_fit, evolved_path.fitlist = path_fitness(evolved_path.path, evolved_path.env)
        return evolved_path







def path_length(path):
    length = 0
    lenlist = []
    for i in range(len(path.vertices) - 1):
        length += dist(path.vertices[i+1] - path.vertices[i])
        lenlist.append(dist(path.vertices[i+1] - path.vertices[i]))
    return length, lenlist

def collision_check(vec1, vec2):
    """
    Function to detect collisions. Using the cross product to determine orientation of vectors.
    :param vec1: Vector class instance
    :param vec2: Vector class instance
    :return: True if a collsion is detected
    """

    start1 = vec1.start
    end1 = vec1.end
    start2 = vec2.start
    end2 = vec2.end


    if (cross_prod(end1 - start1, start2 - start1) * cross_prod(end1 - start1, end2 - start1) <= 0):
        # this condition checks that the cross products have different signs
        if (cross_prod(end2 - start2, start1 - start2) * cross_prod(end2 - start2, end1 - start2) <= 0):
            return True
    return False

def bbox_check(vec, obs):

    if vec.start.x < obs.min_vec.x and vec.end.x < obs.min_vec.x:
        return True
    if vec.start.y < obs.min_vec.y and vec.end.y < obs.min_vec.y:
        return True
    if vec.start.x > obs.max_vec.x and vec.end.x > obs.max_vec.x:
        return True
    if vec.start.y > obs.max_vec.y and vec.end.y > obs.max_vec.y:
        return True

    return False

def full_check(vec, env):
    collision_count = 0
    for obs in env.obstacles:

        if bbox_check(vec, obs):
            continue

        obsvec = Line(obs.vertices[-1], obs.vertices[0])

        collision_count += collision_check(vec, obsvec)

        for i in range(1, len(obs.vertices)):
            obsvec = Line(obs.vertices[i-1], obs.vertices[i])
            collision_count += collision_check(vec, obsvec)
    return collision_count

def path_check(path, env):
    collision_count = 0
    collist = []
    for i in range(len(path.vertices)-1):
        if full_check(Line(path.vertices[i], path.vertices[i+1]), env):
            collision_count += 1
            collist.append(1)
        else:
            collist.append(0)
    return collision_count, collist

def path_smoothness(path):
    jitter = 0
    smoothlist = []
    for i in range(len(path.vertices) - 2):
        vec1 = path.vertices[i+1] - path.vertices[i]
        vec2 = path.vertices[i+2] - path.vertices[i+1]
        dotprod = vec1 * vec2
        norm1 = dist(vec1)
        norm2 = dist(vec2)
        angle = math.acos(myclip(dotprod / (norm1*norm2), -1.0, 1.0))
        jitter += angle**2
        smoothlist.append(angle**2)

    return jitter, smoothlist


def path_fitness(path, env):
    collision_weight, length_weight, smoothness_weight = 50, 1, 1

    if USE_FAST_GENETICS:
        path_coords = [(v.x, v.y) for v in path.vertices]
        obs_coords = [[(v.x, v.y) for v in o.vertices] for o in env.obstacles]
        return fast_genetics.evaluate_path_detailed(path_coords, obs_coords, collision_weight, length_weight, smoothness_weight)

    col_var, col_list = path_check(path, env)
    col_list = list_mul(col_list, collision_weight)
    collision_result = collision_weight * col_var

    len_var, len_list = path_length(path)
    len_list = list_mul(len_list, length_weight)
    length_result = length_weight * len_var

    smooth_var, smooth_list = path_smoothness(path)
    smooth_list = list_mul(smooth_list, smoothness_weight)
    smoothness_result = smoothness_weight * smooth_var

    fitness_list = list_add([col_list, len_list, smooth_list])

    result = collision_result + length_result + smoothness_result
    return result, [collision_result, length_result, smoothness_result], fitness_list
