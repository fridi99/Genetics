from dataclasses import dataclass, field
from misc import *
import numpy as np
import random



class Obstacle:
    def __init__(self, verts):
        self.vertices = []
        minx, miny = 99999, 99999
        maxx, maxy = -99999, -99999
        for elem in verts:
            if isinstance(elem, Vector):
                self.vertices.append(elem)
                if elem.x < minx:
                    minx = elem.x
                if elem.x > maxx:
                    maxx = elem.x
                if elem.y < miny:
                    miny = elem.y
                if elem.y > maxy:
                    maxy = elem.y
            else:
                self.vertices.append(Vector(elem))
                if elem[0] < minx:
                    minx = elem[0]
                if elem[0] > maxx:
                    maxx = elem[0]
                if elem[1] < miny:
                    miny = elem[1]
                if elem[1] > maxy:
                    maxy = elem[1]


        self.min_vec = Vector([minx, miny])
        self.max_vec = Vector([maxx, maxy])

    def get_vertices(self):
        list = []
        for elem in self.vertices:
            list.append(elem.coords)
        return list




@dataclass
class Environment:
    width: float
    height: float
    start: tuple[float, float]
    goal: tuple[float, float]
    obstacles: list[Obstacle] = field(default_factory=list)







def generate_obstacles(env, obstacle_count, vertice_count = 6, obstacle_size = 10):
    for i in range(obstacle_count):
        vertices = []
        center = [random.randint(25, env.width - 25), random.randint(25, env.height - 25)]
        for i in range(vertice_count):
            vertices.append(Vector([center[0] + random.randint(-obstacle_size, obstacle_size), center[1] + random.randint(-obstacle_size, obstacle_size)]))
        env.obstacles.append(Obstacle(vertices))
        




