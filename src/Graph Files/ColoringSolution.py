class ColoringSolution:

    def __init__(self, coloring, recursions, elapsed):
        self.coloring = coloring
        self.recursions = recursions
        self.elapsed = elapsed
        self.colors_used = sorted(set(coloring.values()))
        self.num_colors = len(self.colors_used)