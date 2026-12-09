class ColoringSolution:

    def __init__(self, coloring, recursions, elapsed, *, iterations=None, conflicts=None, seed=None):
        self.coloring = coloring
        self.recursions = recursions
        self.elapsed = elapsed
        self.iterations = iterations
        self.conflicts = conflicts
        self.seed = seed
        self.colors_used = sorted(set(coloring.values()))
        self.num_colors = len(self.colors_used)
