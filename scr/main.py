from environment import *
from GUI import *
from Evolution import *
import misc
import matplotlib.pyplot as plt

rerun = False

def paintit(paintlist):
    for elem in paintlist:
        plt.plot(elem)
        plt.show()


if rerun:
    env = misc.reload_run(path="stable")["environment"]
else:
    env = Environment(200.0, 200.0, (5.0, 90.0), (190.0, 110.0))
    generate_obstacles(env, 30, 3, 20)




EvoMngr = EvolutionManager(env)
EvoMngr.generate_pool(10000, 5)


mngr = GUI_mngr(env, EvoMngr.genepool)

ani = mngr.animated_path(EvoMngr.genepool[0][0], auto_close=True)
plt.show()

runs = 1000
show = int(runs/5)
for i in range(runs):

    #print(f"Evolving generation {i}")
    EvoMngr.evolve(30, 5, 30)
    if i % show == show-1:
        print(f"reached generation {i}")
    #    ani = mngr.animated_path(EvoMngr.genepool[-1][0], auto_close=True, interval=20, close_delay=10)
    #    plt.show()




mngr = GUI_mngr(env, EvoMngr.genepool)
#mngr.create_path_fig(EvoMngr.pastwinners, 300, generation=EvoMngr.generation)
#plt.show()
ani = mngr.draw_paths_sequential(EvoMngr.pastwinners, 10000, auto_close=False,
                                 proportional_interval=True,
                                 save_path="pics/collision_correction.gif",
                                 every_nth=20,
                                 close_delay=1000
                                 )

#mngr.draw(10)
plt.show()
mngr.draw_stats(EvoMngr)
plt.show()

if not rerun:
    misc.save_run(env, EvoMngr)
