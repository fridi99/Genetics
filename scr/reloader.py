import misc
from Evolution import *
from environment import *
from GUI import *

loaded_data = misc.reload_run()
env = loaded_data["environment"]
EvoMngr = loaded_data["Evomngr"]

mngr = GUI_mngr(env, EvoMngr.genepool)
mngr.draw(10)