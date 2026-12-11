import numpy as np
import pickle
import math

#############################################
# Vector Arithmitic
#############################################
def cross_prod(vec1, vec2):
    return vec1.x * vec2.y - vec2.x * vec1.y

def dist(vec1, vec2=None):

    if vec2 is None:
        vec2 = Vector([0, 0])
    return math.sqrt(((vec1.x - vec2.x)**2 + (vec1.y - vec2.y)**2))

def dotprod(vec1, vec2):
    return vec1.x * vec2.x + vec1.y * vec2.y

#############################################
# Geometry Classes
#############################################

class Path:
    def __init__(self, vertices = []):
        self.vertices = []
        for vert in vertices:
            self.vertices.append(vert)

    def append(self, vertex):
        self.vertices.append(vertex)

    def get_vertices(self):
        list = []
        for elem in self.vertices:
            list.append(elem.coords)
        return list

class Line:
    def __init__(self, start, end):
        self.start = start
        self.end = end

    def get_angle(self):
        return math.atan2(self.start.y - self.end.y, self.start.x - self.end.x)

    def get_dist(self):
        return dist(self.start-self.end)


class Vector:
    def __init__(self, coords):
        self.x = coords[0]
        self.y = coords[1]
        self.coords = coords

    @classmethod
    def from_Vector(cls, coords: tuple[float, float]):
        return cls(coords[0], coords[1])

    def __add__(self, other):
        newx = self.x + other.x
        newy = self.y + other.y
        return Vector([newx, newy])

    def __sub__(self, other):
        newx = self.x - other.x
        newy = self.y - other.y
        return Vector([newx, newy])

    def __mul__(self, other):
        return self.x * other.x + self.y * other.y


#############################################
# save/load utils
#############################################


def save_run(env, Evomngr, path = "temp"):
    data_to_save = {
        "environment": env,
        "Evomngr": Evomngr
    }
    with open(path + ".pkl", "wb") as f:
        pickle.dump(data_to_save, f, protocol=pickle.HIGHEST_PROTOCOL)


def reload_run(path = "temp"):
    with open(path + ".pkl", "rb") as f:
        loaded_data = pickle.load(f)
    return loaded_data

#############################################
# misc
#############################################

def myclip(val, min, max):
    val = max if val > max else (min if val < min else val)
    return val

def sublist_extract(list, index):
    sublist = []
    for elem in list:
        sublist.append(elem[index])
    return sublist

def list_mul(list, factor):
    tlist = []
    for elem in list:
        tlist.append(elem*factor)
    return tlist

def list_add(lists):
    tlist = []
    for ite in range(len(lists[0])):
        tlist.append(lists[0][ite])
    for ite in range(len(lists)-1):
        for ite2 in range(len(lists[ite+1])):
            tlist[ite2] += lists[ite+1][ite2]
    return tlist