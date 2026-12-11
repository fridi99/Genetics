import misc
from Evolution import *
from environment import *




class universe:
    def __init__(self, env):
        self.environment = env
        self.initpop = 5000
        self.initkeep = 5
        self.runs = 30
        self.repop = 100
        self.keep = 5
        self.factor = 100
        self.EvoMngr = None


    def simulate(self, path = None):
        if path != None:
            loaded_data = misc.reload_run(path)
            self.environment = loaded_data["environment"]


        EvoMngr = EvolutionManager(self.environment)
        EvoMngr.generate_pool(self.initpop, self.initkeep)
        for i in range(self.runs):
            EvoMngr.evolve(self.repop, self.keep, self.factor)

        self.EvoMngr = EvoMngr

    def evaluate(self):
        best_fit = self.EvoMngr.pastwinners[-1][1]
        worst_fit = self.EvoMngr.pastwinners[0][1]
        print(str(best_fit) + "   " + str(worst_fit))
        print(best_fit/worst_fit)
        #for elem in EvoMngr.pastwinners:


env = Environment(200.0, 200.0, (5.0, 90.0), (190.0, 90.0))
generate_obstacles(env, 30, 3, 15)

uni1 = universe(env)
uni1.initkeep = 50
uni1.keep = 50
uni1.repop = 10

uni1.simulate()
uni1.evaluate()

uni2 = universe(env)
uni2.simulate()
uni2.evaluate()