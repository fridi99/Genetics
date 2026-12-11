
import misc


class PerfTracker:
    def __init__(self):
        self.generational_fitness = []
        self.best_per_generation = []

    def log(self, EvoMngr):
        self.generational_fitness.append([EvoMngr.generation,
                                           misc.sublist_extract(EvoMngr.genepool, 1),
                                           misc.sublist_extract(EvoMngr.genepool, 2)])
        self.best_per_generation.append([EvoMngr.genepool[0][1], EvoMngr.genepool[0][2]])


