import os

import matplotlib
noshow = False
img_dir = "pics"
if noshow:
    matplotlib.use("Agg")

import misc

from matplotlib.animation import FuncAnimation, PillowWriter
import matplotlib.cm as cm
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import matplotlib as mpl
import matplotlib.lines as mlines
import matplotlib.patches as mpatches
import matplotlib.path as mpath


THEMES = {
    "dark": {
        "fig_bg": "#0B1120",
        "ax_bg": "#111827",
        "grid": "#334155",
        "spine": "#334155",
        "text_primary": "#F8FAFC",
        "text_secondary": "#94A3B8",
        "obs_shadow": "#060913",
        "obs_face": "#243244",
        "obs_edge": "#64748B",
        "start": "#10B981",
        "goal": "#F43F5E",
        "marker_edge": "#F8FAFC",
        "prev_path": "#94A3B8",
        "prev_alpha": 0.22,
        "default_path": "#38BDF8",
        "legend_bg": "#0F172A",
        "legend_edge": "#334155",
        "cmap_colors": ["#22D3EE", "#34D399", "#FACC15", "#FB923C", "#F43F5E"],
        "accent_1": "#22D3EE",
        "accent_2": "#FACC15",
        "accent_3": "#F43F5E",
        "accent_4": "#A78BFA",
    },
    "light": {
        "fig_bg": "#FFFFFF",
        "ax_bg": "#F8FAFC",
        "grid": "#CBD5E1",
        "spine": "#CBD5E1",
        "text_primary": "#0F172A",
        "text_secondary": "#475569",
        "obs_shadow": "#CBD5E1",
        "obs_face": "#475569",
        "obs_edge": "#1E293B",
        "start": "#059669",
        "goal": "#E11D48",
        "marker_edge": "#FFFFFF",
        "prev_path": "#64748B",
        "prev_alpha": 0.25,
        "default_path": "#0284C7",
        "legend_bg": "#FFFFFF",
        "legend_edge": "#CBD5E1",
        "cmap_colors": ["#0284C7", "#059669", "#D97706", "#EA580C", "#DC2626"],
        "accent_1": "#0284C7",
        "accent_2": "#D97706",
        "accent_3": "#DC2626",
        "accent_4": "#7C3AED",
    },
}


class VariablePillowWriter(PillowWriter):
    """PillowWriter that supports variable duration (in milliseconds) per frame."""
    def __init__(self, durations, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.durations = durations

    def finish(self):
        self._frames[0].save(
            self.outfile,
            save_all=True,
            append_images=self._frames[1:],
            duration=self.durations,
            loop=0
        )


class GUI_mngr:
    def __init__(self, env, pathlist, theme="dark"):
        self.env = env
        self.pathlist = pathlist
        self.theme_name = theme if theme in THEMES else "dark"
        self.theme = THEMES[self.theme_name]
        self._cmap = mcolors.LinearSegmentedColormap.from_list(
            f"genetics_fit_{self.theme_name}", self.theme["cmap_colors"]
        )

    def set_path(self, pathlist):
        self.pathlist = pathlist

    def draw(self, path_count):
        self.create_path_fig(self.pathlist, path_count)

    def _setup_env_axes(self, figsize=(9.2, 7.6), dpi=115, title=None):
        """Creates a styled environment figure with obstacles, grid, start/goal markers, and legend."""
        t = self.theme
        fig, ax = plt.subplots(figsize=figsize, dpi=dpi)
        fig.patch.set_facecolor(t["fig_bg"])
        ax.set_facecolor(t["ax_bg"])

        pad_x = self.env.width * 0.025
        pad_y = self.env.height * 0.025
        ax.set_xlim(-pad_x, self.env.width + pad_x)
        ax.set_ylim(-pad_y, self.env.height + pad_y)
        ax.set_aspect("equal")

        # Subtle coordinate grid & clean borders
        ax.grid(True, linestyle="--", linewidth=0.65, color=t["grid"], alpha=0.45, zorder=0)
        ax.set_axisbelow(True)
        for spine in ax.spines.values():
            spine.set_color(t["spine"])
            spine.set_linewidth(1.1)

        # Environment boundary box
        boundary = mpatches.Rectangle(
            (0, 0), self.env.width, self.env.height,
            fill=False, edgecolor=t["spine"], linewidth=1.2, linestyle="-", alpha=0.75, zorder=1
        )
        ax.add_patch(boundary)

        ax.tick_params(colors=t["text_secondary"], labelsize=9, length=4, width=0.8)
        ax.set_xlabel("X Position", color=t["text_secondary"], fontsize=10, labelpad=6, fontweight="medium")
        ax.set_ylabel("Y Position", color=t["text_secondary"], fontsize=10, labelpad=6, fontweight="medium")

        # Obstacles with subtle drop shadow for depth
        shadow_dx = self.env.width * 0.008
        shadow_dy = -self.env.height * 0.008
        for elem in self.env.obstacles:
            verts = elem.get_vertices()
            shadow_verts = [(v[0] + shadow_dx, v[1] + shadow_dy) for v in verts]
            ax.add_patch(mpatches.Polygon(
                shadow_verts, closed=True,
                facecolor=t["obs_shadow"], edgecolor="none", alpha=0.55, zorder=1.4
            ))
            ax.add_patch(mpatches.Polygon(
                verts, closed=True,
                facecolor=t["obs_face"], edgecolor=t["obs_edge"],
                linewidth=1.25, alpha=0.95, zorder=1.5
            ))

        # Start & Goal markers with soft outer halo
        ax.scatter(*self.env.start, color=t["start"], s=280, alpha=0.25, edgecolors="none", zorder=5)
        ax.scatter(
            *self.env.start, color=t["start"], s=95,
            edgecolors=t["marker_edge"], linewidths=1.8, marker="o", zorder=6
        )

        ax.scatter(*self.env.goal, color=t["goal"], s=320, alpha=0.25, edgecolors="none", zorder=5)
        ax.scatter(
            *self.env.goal, color=t["goal"], s=140,
            edgecolors=t["marker_edge"], linewidths=1.5, marker="*", zorder=6
        )

        # Clean legend
        legend_handles = [
            mlines.Line2D([], [], color=t["start"], marker="o", linestyle="None",
                          markersize=7.5, markeredgecolor=t["marker_edge"], markeredgewidth=1.2, label="Start"),
            mlines.Line2D([], [], color=t["goal"], marker="*", linestyle="None",
                          markersize=9.5, markeredgecolor=t["marker_edge"], markeredgewidth=1.0, label="Goal"),
            mpatches.Patch(facecolor=t["obs_face"], edgecolor=t["obs_edge"], linewidth=1.1, label="Obstacle"),
        ]
        leg = ax.legend(
            handles=legend_handles, loc="upper left", frameon=True,
            facecolor=t["legend_bg"], edgecolor=t["legend_edge"],
            framealpha=0.88, fontsize=9, borderpad=0.6, handletextpad=0.6
        )
        for text in leg.get_texts():
            text.set_color(t["text_primary"])

        if title:
            ax.set_title(title, color=t["text_primary"], fontsize=13, fontweight="bold", pad=12)

        return fig, ax

    def _add_fitness_colorbar(self, fig, ax, fitness_values):
        """Adds a styled fitness colorbar and returns (norm, cmap)."""
        t = self.theme
        cmap = self._cmap
        if not fitness_values:
            return None, cmap

        min_fit = min(fitness_values)
        max_fit = max(fitness_values)
        norm = mcolors.Normalize(vmin=min_fit, vmax=max(max_fit, min_fit + 1e-6))
        sm = cm.ScalarMappable(norm=norm, cmap=cmap)
        sm.set_array([])
        cbar = fig.colorbar(sm, ax=ax, fraction=0.042, pad=0.03)
        cbar.set_label("Fitness Score (Lower = Better)", color=t["text_secondary"],
                       fontsize=10, rotation=270, labelpad=18, fontweight="medium")
        cbar.ax.yaxis.set_tick_params(color=t["text_secondary"], labelsize=8.5)
        plt.setp(cbar.ax.get_yticklabels(), color=t["text_secondary"])
        cbar.outline.set_edgecolor(t["spine"])
        cbar.outline.set_linewidth(0.9)
        return norm, cmap

    def animated_path(self, paths, path_count=None, auto_close=False, interval=50, close_delay=1000, save_path=None, fps=20):
        """
        Animates a single path or a list of paths sequentially.
        Previous paths are greyed out as new ones are drawn.
        Adds color mapping and updates the title to reflect the active path.
        """
        if not isinstance(paths, list):
            raw_list = [paths]
        else:
            raw_list = paths

        if path_count is not None:
            raw_list = raw_list[:path_count]

        parsed_paths = []
        for elem in raw_list:
            if isinstance(elem, (list, tuple)) and len(elem) >= 2:
                parsed_paths.append((elem[0], elem[1]))
            else:
                parsed_paths.append((elem, None))

        if len(parsed_paths) == 0:
            return None

        t = self.theme
        fig, ax = self._setup_env_axes()

        fitness_values = [f for _, f in parsed_paths if f is not None]
        norm, cmap = self._add_fitness_colorbar(fig, ax, fitness_values)

        active_glow, = ax.plot(
            [], [], lw=6.0, alpha=0.22,
            solid_capstyle="round", solid_joinstyle="round", zorder=3.5
        )
        active_line, = ax.plot(
            [], [], lw=2.4,
            solid_capstyle="round", solid_joinstyle="round", zorder=4
        )
        head_dot, = ax.plot(
            [], [], marker="o", markersize=5.5, linestyle="None",
            markerfacecolor=t["marker_edge"], markeredgewidth=1.6, zorder=4.5
        )

        grey_lines = []
        current_path_tracker = [-1]

        # Build frame schedule: ('draw' / 'finish' / 'pause' / 'close', path_idx, vert_idx)
        schedule = []
        for p_idx, (path_gene, _) in enumerate(parsed_paths):
            verts = path_gene.path.vertices
            for v_idx in range(1, len(verts) + 1):
                schedule.append(('draw', p_idx, v_idx))
            schedule.append(('finish', p_idx, len(verts)))

        if auto_close:
            pause_frames = int(max(0, close_delay) / interval)
            for _ in range(pause_frames):
                schedule.append(('pause', len(parsed_paths) - 1, len(parsed_paths[-1][0].path.vertices)))
            schedule.append(('close', len(parsed_paths) - 1, len(parsed_paths[-1][0].path.vertices)))
            repeat = False
        else:
            repeat = True

        total_paths = len(parsed_paths)
        fig.tight_layout()

        def update(frame_idx):
            if frame_idx == 0:
                for g in grey_lines:
                    g.remove()
                grey_lines.clear()
                current_path_tracker[0] = -1

            action, p_idx, v_idx = schedule[frame_idx]
            path_gene, fitness = parsed_paths[p_idx]
            verts = path_gene.path.vertices

            if norm is not None and fitness is not None:
                color = cmap(norm(fitness))
            else:
                color = t["default_path"]

            if p_idx != current_path_tracker[0]:
                current_path_tracker[0] = p_idx
                active_line.set_color(color)
                active_glow.set_color(color)
                head_dot.set_markeredgecolor(color)
                if fitness is not None:
                    ax.set_title(
                        f"Path {p_idx + 1} / {total_paths}   •   Fitness: {fitness:.2f}",
                        color=t["text_primary"], fontsize=13, fontweight="bold", pad=12
                    )
                else:
                    ax.set_title(
                        f"Path {p_idx + 1} / {total_paths}",
                        color=t["text_primary"], fontsize=13, fontweight="bold", pad=12
                    )

            if action == 'draw':
                cur = verts[:v_idx]
                xs = [v.x for v in cur]
                ys = [v.y for v in cur]
                active_line.set_data(xs, ys)
                active_glow.set_data(xs, ys)
                head_dot.set_data([xs[-1]], [ys[-1]])
            elif action == 'finish':
                xs = [v.x for v in verts]
                ys = [v.y for v in verts]
                head_dot.set_data([], [])
                if p_idx < total_paths - 1:
                    g, = ax.plot(
                        xs, ys, color=t["prev_path"], alpha=t["prev_alpha"],
                        lw=1.0, solid_capstyle="round", zorder=2
                    )
                    grey_lines.append(g)
                    active_line.set_data([], [])
                    active_glow.set_data([], [])
                else:
                    active_line.set_data(xs, ys)
                    active_glow.set_data(xs, ys)
            elif action == 'close':
                plt.close(fig)

            return (active_glow, active_line, head_dot)

        ani = FuncAnimation(fig=fig,
                            func=update,
                            frames=len(schedule),
                            interval=interval,
                            repeat=repeat)

        if save_path:
            out_dir = os.path.dirname(save_path)
            if out_dir:
                os.makedirs(out_dir, exist_ok=True)
            ani.save(save_path, writer="pillow", fps=fps)

        return ani

    def draw_paths_sequential(self, paths, path_count=None, every_nth=1, interval=400, proportional_interval=False, min_interval=10, auto_close=False, close_delay=1000, save_path=None, fps=None, step=None):
        """
        Draws paths one after the other completely (all at once per step),
        greying out previous paths in the background.

        :param paths: List of [path_gene, fitness] or list of path_gene objects.
        :param path_count: Maximum number of paths to draw (optional).
        :param every_nth: Only draw every nth path (e.g. every_nth=5).
        :param interval: Base / maximum delay between paths in milliseconds (default 400ms).
        :param proportional_interval: If True, delay is proportional to the normalized fitness improvement
                                      over the previous drawn path (with minimum interval 10ms).
        :param min_interval: Minimum delay between paths in milliseconds (default 10ms).
        :param auto_close: Whether to automatically close the figure on finish.
        :param close_delay: Milliseconds to keep final path visible before closing (if auto_close=True).
        :param save_path: Filepath to save as GIF (e.g. 'pics/run.gif').
        :param fps: Framerate for saved GIF (ignored when proportional_interval=True).
        :param step: Alias for every_nth.
        :return: FuncAnimation instance.
        """
        if step is not None:
            every_nth = step

        if not isinstance(paths, list):
            raw_list = [paths]
        else:
            raw_list = paths

        if path_count is not None:
            raw_list = raw_list[:path_count]

        parsed_paths = []
        for orig_idx, elem in enumerate(raw_list):
            if isinstance(elem, (list, tuple)) and len(elem) >= 2:
                parsed_paths.append((elem[0], elem[1], orig_idx))
            else:
                parsed_paths.append((elem, None, orig_idx))

        if len(parsed_paths) == 0:
            return None

        total_original_paths = len(parsed_paths)

        # Sample every nth path
        if every_nth is not None and every_nth > 1:
            parsed_paths = parsed_paths[::every_nth]

        total_paths = len(parsed_paths)

        # Calculate per-path durations
        durations = []
        if proportional_interval:
            fitness_seq = [f for _, f, _ in parsed_paths]
            if all(f is not None for f in fitness_seq) and len(fitness_seq) > 1:
                improvements = []
                for i in range(1, len(fitness_seq)):
                    # Lower score is better fitness; improvement = previous - current
                    diff = fitness_seq[i - 1] - fitness_seq[i]
                    improvements.append(max(0.0, diff))

                max_imp = max(improvements) if improvements else 0.0

                # Initial path gets standard interval
                durations.append(max(min_interval, interval))

                for imp in improvements:
                    if max_imp > 0:
                        norm_imp = imp / max_imp
                        dur = int(min_interval + norm_imp * (interval - min_interval))
                    else:
                        dur = min_interval
                    durations.append(max(min_interval, dur))
            else:
                durations = [max(min_interval, interval)] * total_paths
        else:
            durations = [max(min_interval, interval)] * total_paths

        t = self.theme
        fig, ax = self._setup_env_axes()

        fitness_values = [f for _, f, _ in parsed_paths if f is not None]
        norm, cmap = self._add_fitness_colorbar(fig, ax, fitness_values)

        active_glow, = ax.plot(
            [], [], lw=6.5, alpha=0.22,
            solid_capstyle="round", solid_joinstyle="round", zorder=3.5
        )
        active_line, = ax.plot(
            [], [], lw=2.6,
            solid_capstyle="round", solid_joinstyle="round", zorder=4
        )
        grey_lines = []

        # Schedule: show each complete path sequentially
        schedule = [('show', i) for i in range(total_paths)]
        all_frame_durations = list(durations)

        if auto_close:
            pause_frames = int(max(0, close_delay) / interval) if not proportional_interval else 1
            for _ in range(pause_frames):
                schedule.append(('pause', total_paths - 1))
                all_frame_durations.append(close_delay if proportional_interval else interval)
            schedule.append(('close', total_paths - 1))
            all_frame_durations.append(min_interval)
            repeat = False
        else:
            repeat = True

        fig.tight_layout()

        def update(frame_idx):
            action, p_idx = schedule[frame_idx]

            if frame_idx == 0:
                for g in grey_lines:
                    g.remove()
                grey_lines.clear()

            # Dynamically update interval for GUI timer
            cur_dur = all_frame_durations[frame_idx]
            ani._interval = cur_dur
            if hasattr(ani, 'event_source') and ani.event_source is not None:
                ani.event_source.interval = cur_dur

            if action == 'show':
                # Grey out previous path
                if p_idx > 0:
                    prev_path, _, _ = parsed_paths[p_idx - 1]
                    p_verts = prev_path.path.vertices
                    g, = ax.plot(
                        [v.x for v in p_verts], [v.y for v in p_verts],
                        color=t["prev_path"], alpha=t["prev_alpha"],
                        lw=0.95, solid_capstyle="round", zorder=2
                    )
                    grey_lines.append(g)

                # Render current path completely
                cur_path, fitness, orig_idx = parsed_paths[p_idx]
                verts = cur_path.path.vertices
                xs = [v.x for v in verts]
                ys = [v.y for v in verts]

                if norm is not None and fitness is not None:
                    color = cmap(norm(fitness))
                else:
                    color = t["default_path"]

                active_line.set_color(color)
                active_glow.set_color(color)
                active_line.set_data(xs, ys)
                active_glow.set_data(xs, ys)

                if fitness is not None:
                    if every_nth is not None and every_nth > 1:
                        title_str = f"Generation {orig_idx + 1} / {total_original_paths}   •   Fitness: {fitness:.2f}"
                    else:
                        title_str = f"Path {p_idx + 1} / {total_paths}   •   Fitness: {fitness:.2f}"
                else:
                    title_str = f"Path {p_idx + 1} / {total_paths}"

                ax.set_title(title_str, color=t["text_primary"], fontsize=13, fontweight="bold", pad=12)

            elif action == 'close':
                plt.close(fig)

            return (active_glow, active_line)

        ani = FuncAnimation(fig=fig,
                            func=update,
                            frames=len(schedule),
                            interval=all_frame_durations[0],
                            repeat=repeat)

        if save_path:
            out_dir = os.path.dirname(save_path)
            if out_dir:
                os.makedirs(out_dir, exist_ok=True)
            if proportional_interval:
                writer = VariablePillowWriter(durations=all_frame_durations)
                ani.save(save_path, writer=writer)
            else:
                gif_fps = fps if fps is not None else max(1, int(1000 / interval))
                ani.save(save_path, writer="pillow", fps=gif_fps)

        return ani

    # Alias for convenience
    animated_paths_complete = draw_paths_sequential

    def create_path_fig(self, paths, path_count, generation=0):
        """
        The draw_paths function is used to print paths up to path_count.
        :param paths:
        :param path_count:
        :param generation:
        :return:
        """
        t = self.theme
        fig, ax = self._setup_env_axes(title=f"Generation {generation}")
        line = None

        if isinstance(paths, list):
            if len(paths) > 0:
                subset = paths[:path_count]
                fitness_values = misc.sublist_extract(subset, 1)
                norm, cmap = self._add_fitness_colorbar(fig, ax, fitness_values)

                # Draw worst-to-best so the fittest path renders on top
                indexed = sorted(enumerate(subset), key=lambda x: x[1][1], reverse=True)
                best_idx = indexed[-1][0]

                for idx, elem in indexed:
                    color = cmap(norm(elem[1]))
                    is_best = (idx == best_idx)
                    verts = elem[0].path.get_vertices()
                    xs = [v[0] for v in verts]
                    ys = [v[1] for v in verts]
                    if is_best:
                        ax.plot(xs, ys, color=color, lw=6.0, alpha=0.24,
                                solid_capstyle="round", solid_joinstyle="round", zorder=3.5)
                        ax.plot(xs, ys, color=color, lw=2.5, alpha=1.0,
                                solid_capstyle="round", solid_joinstyle="round", zorder=4)
                    else:
                        ax.plot(xs, ys, color=color, lw=1.35, alpha=0.65,
                                solid_capstyle="round", solid_joinstyle="round", zorder=2.5)

                best_fit = min(fitness_values)
                ax.set_title(
                    f"Generation {generation}   •   Best Fitness: {best_fit:.2f}",
                    color=t["text_primary"], fontsize=13, fontweight="bold", pad=12
                )
        else:
            line, = ax.plot([], [], color=t["default_path"], lw=2.4,
                            solid_capstyle="round", solid_joinstyle="round", zorder=4)

        fig.tight_layout()
        return fig, ax, line

    def draw_stats(self, EvoMngr, save_path=None, show=True, log_scale=True):
        """
        Draws a 4-panel analytics dashboard for the evolution run:
        1. Best & Mean Pool Fitness over generations (with min-max spread band)
        2. Fitness Component Breakdown (Collisions, Length, Smoothness)
        3. Cumulative Improvement (%) over generations
        4. Final Winner Breakdown & Summary Stats

        :param log_scale: If True, uses a symmetric logarithmic scale on the Final Winner Breakdown axis (Panel 4).
        """
        t = self.theme
        PerTrck = EvoMngr.PerTrck
        if not PerTrck.best_per_generation:
            return None

        generations = [entry[0] for entry in PerTrck.generational_fitness]
        best_fitness = [entry[0] for entry in PerTrck.best_per_generation]
        pool_means = [sum(entry[1]) / len(entry[1]) if entry[1] else 0.0 for entry in PerTrck.generational_fitness]
        pool_maxs = [max(entry[1]) if entry[1] else 0.0 for entry in PerTrck.generational_fitness]

        has_breakdown = all(
            isinstance(entry[1], (list, tuple)) and len(entry[1]) >= 3
            for entry in PerTrck.best_per_generation
        )

        fig, axes = plt.subplots(2, 2, figsize=(13, 8.2), dpi=115)
        fig.patch.set_facecolor(t["fig_bg"])
        fig.suptitle(
            f"Evolution Analytics Dashboard   •   {len(generations)} Generations",
            color=t["text_primary"], fontsize=15, fontweight="bold", y=0.98
        )

        def _style_ax(ax, title, xlabel, ylabel):
            ax.set_facecolor(t["ax_bg"])
            ax.grid(True, which="major", linestyle="--", linewidth=0.6, color=t["grid"], alpha=0.5)
            ax.grid(True, which="minor", linestyle=":", linewidth=0.4, color=t["grid"], alpha=0.25)
            ax.set_axisbelow(True)
            for spine in ("top", "right"):
                ax.spines[spine].set_visible(False)
            for spine in ("bottom", "left"):
                ax.spines[spine].set_color(t["spine"])
                ax.spines[spine].set_linewidth(1.0)
            ax.tick_params(which="both", colors=t["text_secondary"], labelsize=9)
            ax.set_title(title, color=t["text_primary"], fontsize=11.5, fontweight="bold", pad=10)
            ax.set_xlabel(xlabel, color=t["text_secondary"], fontsize=9.5, labelpad=5)
            ax.set_ylabel(ylabel, color=t["text_secondary"], fontsize=9.5, labelpad=5)

        # Panel 1: Best & Pool Fitness Convergence
        ax1 = axes[0, 0]
        _style_ax(ax1, "Fitness Convergence", "Generation", "Fitness Score (Lower = Better)")
        ax1.fill_between(
            generations, best_fitness, pool_maxs,
            color=t["accent_1"], alpha=0.14, label="Pool Range (Best–Worst)"
        )
        ax1.plot(generations, pool_means, color=t["accent_2"], lw=1.4, linestyle="--", alpha=0.85, label="Pool Mean")
        ax1.plot(generations, best_fitness, color=t["accent_1"], lw=2.3, label="Best Fitness")
        leg1 = ax1.legend(facecolor=t["legend_bg"], edgecolor=t["legend_edge"], fontsize=8.5, framealpha=0.9)
        for txt in leg1.get_texts():
            txt.set_color(t["text_primary"])

        # Panel 2: Fitness Components over Time
        ax2 = axes[0, 1]
        _style_ax(ax2, "Best Path Fitness Breakdown", "Generation", "Penalty / Cost")
        if has_breakdown:
            col_series = [entry[1][0] for entry in PerTrck.best_per_generation]
            len_series = [entry[1][1] for entry in PerTrck.best_per_generation]
            smo_series = [entry[1][2] for entry in PerTrck.best_per_generation]
            ax2.plot(generations, col_series, color=t["accent_3"], lw=2.0, label="Collision Penalty")
            ax2.plot(generations, len_series, color=t["accent_1"], lw=2.0, label="Path Length")
            ax2.plot(generations, smo_series, color=t["accent_4"], lw=2.0, label="Smoothness")
            leg2 = ax2.legend(facecolor=t["legend_bg"], edgecolor=t["legend_edge"], fontsize=8.5, framealpha=0.9)
            for txt in leg2.get_texts():
                txt.set_color(t["text_primary"])
        else:
            ax2.text(0.5, 0.5, "No component breakdown logged", transform=ax2.transAxes,
                     ha="center", va="center", color=t["text_secondary"], fontsize=10)

        # Panel 3: Cumulative Fitness Improvement (%)
        ax3 = axes[1, 0]
        _style_ax(ax3, "Cumulative Improvement", "Generation", "Improvement vs. Gen 1 (%)")
        init_fit = best_fitness[0] if best_fitness[0] != 0 else 1e-9
        pct_imp = [100.0 * (init_fit - f) / init_fit for f in best_fitness]
        ax3.fill_between(generations, 0, pct_imp, color=t["start"], alpha=0.18)
        ax3.plot(generations, pct_imp, color=t["start"], lw=2.2)

        # Panel 4: Final Winner Component Bar Chart & Summary
        ax4 = axes[1, 1]
        x4_label = "Cost Contribution (log scale)" if log_scale else "Cost Contribution"
        _style_ax(ax4, "Final Winner Breakdown", x4_label, "")
        if has_breakdown:
            final_col, final_len, final_smo = PerTrck.best_per_generation[-1][1][:3]
            labels = ["Smoothness", "Collisions", "Path Length"]
            values = [final_smo, final_col, final_len]
            colors = [t["accent_4"], t["accent_3"], t["accent_1"]]
            bars = ax4.barh(labels, values, color=colors, height=0.52, alpha=0.9, edgecolor=t["spine"])
            max_v = max(values) if values else 1.0
            if log_scale:
                ax4.set_xscale("symlog", linthresh=1.0)
                ax4.set_xlim(0, max(max_v * 3.5, 10.0))
            else:
                ax4.set_xlim(0, max(max_v * 1.25, 1.0))

            for bar, val in zip(bars, values):
                ax4.annotate(
                    f"{val:.2f}",
                    xy=(val, bar.get_y() + bar.get_height() / 2),
                    xytext=(6, 0), textcoords="offset points",
                    va="center", ha="left",
                    color=t["text_primary"], fontsize=9.5, fontweight="bold"
                )
        else:
            ax4.axis("off")

        total_imp = pct_imp[-1] if pct_imp else 0.0
        summary_text = (
            f"Initial Best:  {best_fitness[0]:.2f}\n"
            f"Final Best:    {best_fitness[-1]:.2f}\n"
            f"Improvement:   {total_imp:.1f}%"
        )
        ax4.text(
            0.97, 0.08, summary_text, transform=ax4.transAxes,
            ha="right", va="bottom", family="monospace", fontsize=9,
            color=t["text_primary"],
            bbox=dict(boxstyle="round,pad=0.5", facecolor=t["legend_bg"],
                      edgecolor=t["legend_edge"], alpha=0.92)
        )

        fig.tight_layout(rect=[0, 0, 1, 0.94])

        if save_path:
            out_dir = os.path.dirname(save_path)
            if out_dir:
                os.makedirs(out_dir, exist_ok=True)
            fig.savefig(save_path, dpi=140, facecolor=fig.get_facecolor())

        if show and not noshow:
            plt.show()

        return fig


