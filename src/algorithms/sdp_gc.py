import random
from scipy.optimize import linear_sum_assignment
from time import perf_counter
from coloring_solution import ColoringSolution

DETAILED_REPLAY_ROUNDS = 1

# get edges into the graph

def get_edges (graph): 
    edges=[]

    for vertex in graph.vertices:
        for neighbor in sorted(graph.adjacency_list[vertex]):
            # to count every connection once
            if vertex<neighbor:
                edges.append((vertex , neighbor))

    return edges 

# count connections who is end points have the same colour
def count_conflicts(edges,colouring):
    conflicts=0

    for u,v in edges:
        if colouring[u] == colouring[v]:
            conflicts += 1
    return conflicts


# return the best colouring of the population with its conflicts
def find_best_colouring(edges,population):
    best_colouring = None
    best_conflicts = None

    for colouring in population:
        conflicts = count_conflicts(edges, colouring)

        if best_colouring is None or conflicts < best_conflicts:
            best_colouring = colouring.copy()
            best_conflicts = conflicts

        if best_conflicts == 0:
            break

    return best_colouring , best_conflicts



# create a list of random guesses to color the graph
def create_population(graph,num_colours,population_size,rng):
    population=[]

    # outer loop for guesses 
    for _ in range(population_size):
        colouring={}
        # inner loop to colour each guess
        for vertix in graph.vertices:
            colouring[vertix] = rng.randint(1,num_colours)

        population.append(colouring)

    return population

# here we are splitting the graph to two parts by selecting random edges 
# the sdp-gc does that to get diffrent parent better at couloring each group
# then crossover two children from them assuming getting a better chance of a valid colouring
def karger_cut(graph,edges,rng):
    group_of = {vertex: vertex for vertex in graph.vertices}
    group_count = len(graph.vertices)

    while group_count > 2:
        available_edges = []

        for u,v in edges:
            if group_of[u] != group_of[v]:
                available_edges.append((u,v))

        if available_edges:
            u,v = rng.choice(available_edges)
            keep = group_of[u]
            merge = group_of[v]
        else:
            # disconnect graph
            remaining_groups = list(dict.fromkeys(group_of.values()))
            keep , merge = rng.sample(remaining_groups, 2)

        for vertex in graph.vertices:
            if group_of[vertex]==merge:
                group_of[vertex]=keep
        
        group_count -=1

    first_group = group_of[graph.vertices[0]]
    side_a = set()
    side_b = set()

    for vertex in graph.vertices:
        if group_of[vertex] == first_group:
            side_a.add(vertex)
        else:
            side_b.add(vertex)

    return side_a,side_b


# best fitness on each part of the graph we just splitted

def local_fitness(edges,colouring,side):
    internal_edges = 0
    correct_edges = 0

    for u,v in edges:
        if u in side and v in side:
            internal_edges +=1

            if colouring[u] != colouring[v]:
                correct_edges +=1

    # if a side has no edges it avoids dividing by zero
    
    if internal_edges == 0:
        return 1.0
    
    return correct_edges/internal_edges


# chosing random parents from the population 
# but better scores have the best chancesof being selected
# this is according to the algorithm i proposed

def roulette_selection(scores,rng):
    total = sum(scores)

    if total == 0:
        return rng.randrange(len(scores))

    pick = rng.random() * total
    cumulative =0.0

    for index , score in enumerate(scores):
        cumulative += score

        if pick < cumulative:
            return index

    return max(index for index, score in enumerate(scores)if score>0)


def crossover(parent_1, parent_2, side_a, side_b):
    child_1 = {}
    child_2 = {}

    for vertex in side_a:
        child_1[vertex] = parent_1[vertex]
        child_2[vertex] = parent_2[vertex]

    for vertex in side_b:
        child_1[vertex] = parent_2[vertex]
        child_2[vertex] = parent_1[vertex]

    return child_1 , child_2


# harmonisation 


def build_cost_table(child, edges, side_b, num_colours):
    #Count the crossing-edge clashes for each possible colour change on side B
    cost = [[0] * num_colours for _ in range(num_colours)]

    for u, v in edges:
        # Skip edges whose endpoints are on the same side.
        if (u in side_b) == (v in side_b):
            continue

        if u in side_b:
            vertex_b, vertex_a = u, v
        else:
            vertex_b, vertex_a = v, u

        old_colour_b = child[vertex_b]
        colour_a = child[vertex_a]

        # This edge clashes if we rename its B colour to match its A colour.
        # Colours start at 1, while table positions start at 0.
        cost[old_colour_b - 1][colour_a - 1] += 1

    return cost


def harmonise(child, edges, side_b, num_colours):
    #Rename colours on side B to minimise clashes across the cut
    cost = build_cost_table(child, edges, side_b, num_colours)

    # Choose one column per row with the lowest possible total cost.
    rows, columns = linear_sum_assignment(cost)

    colour_map = {}
    for row, column in zip(rows, columns):
        old_colour = int(row) + 1
        new_colour = int(column) + 1
        colour_map[old_colour] = new_colour

    # Read each original colour from child and write its new colour to the copy.
    harmonised_child = child.copy()
    for vertex in side_b:
        old_colour = child[vertex]
        harmonised_child[vertex] = colour_map[old_colour]

    return harmonised_child

#mutate , give each vertex in the harmonised child a chance to recieve a random colour 
def mutate(child , num_colours ,pm , rng):
    for vertex in sorted(child):
        if rng.random() < pm:
            child[vertex] = rng.randint(1, num_colours)

    return child


# replace the worst parent by the bes child
# it replaces the worst parent by the best child even if the worst parent is better than the best child
# the research paper i propsed do that to maintain diversty
# i added a small commented change that only replaces after making sure the best child is better than the worst parrrent

def replace_parent(population, index_1, index_2, child_1, child_2, edges):
    child_1_score = count_conflicts(edges, child_1)
    child_2_score = count_conflicts(edges, child_2)

    if child_1_score <= child_2_score:
        best_child = child_1
        child_score = child_1_score
    else:
        best_child = child_2
        child_score = child_2_score

    parent_1_score = count_conflicts(edges, population[index_1])
    parent_2_score = count_conflicts(edges, population[index_2])

    if parent_1_score >= parent_2_score:
        replace_index = index_1
    else:
        replace_index = index_2

    # The paper replaces the worse selected parent with the better child,
    # even when the child has more conflicts. This can help maintain diversity.
    population[replace_index] = best_child

    # Alternative: replace the parent only when the child has fewer conflicts.
    # comment out the assignment above and uncomment both lines below.
    # if child_score < max(parent_1_score, parent_2_score):
    #     population[replace_index] = best_child

    return best_child, child_score



def run_sdp_gc(graph, num_colours, population_size, pm, max_iterations,
               seed=None, on_progress=None, on_frame=None):
    if not graph.vertices:
        raise ValueError("The graph must contain at least one vertex.")
    if num_colours < 1 or population_size < 1:
        raise ValueError("Use at least one colour and one candidate.")
    if not 0 <= pm <= 1:
        raise ValueError("Mutation probability must be between 0 and 1.")
    if max_iterations < 0:
        raise ValueError("The iteration limit cannot be negative.")

    # Set up the starting population once.
    start_time = perf_counter()
    if seed is None:
        seed = random.SystemRandom().randrange(2**32)
    rng = random.Random(seed)
    edges = get_edges(graph)
    population = create_population(graph, num_colours, population_size, rng)
    best_colouring, best_conflicts = find_best_colouring(edges, population)

    # Tareq Saeed added: optional replay observes this run without drawing extra random numbers.
    iteration = 0
    if on_frame is not None:
        on_frame(0, "Initial population · best candidate", best_colouring, None)
    if on_progress is not None:
        on_progress(iteration, best_conflicts)

    while best_conflicts > 0 and iteration < max_iterations:
        # Use one cut for every candidate in this round.
        side_a, side_b = karger_cut(graph, edges, rng)

        scores_a = []
        scores_b = []
        for colouring in population:
            scores_a.append(local_fitness(edges, colouring, side_a))
            scores_b.append(local_fitness(edges, colouring, side_b))

        # Pick a parent for each side, then create two complete children.
        index_1 = roulette_selection(scores_a, rng)
        index_2 = roulette_selection(scores_b, rng)

        # Tareq Saeed added: show the first round in detail, then report the current best each round.
        record_round = on_frame is not None and iteration < DETAILED_REPLAY_ROUNDS
        if record_round:
            on_frame(iteration + 1, "Cut and selection · parent for A", population[index_1], side_b)
            on_frame(iteration + 1, "Selection · parent for B", population[index_2], side_b)

        child_1, child_2 = crossover(
            population[index_1], population[index_2], side_a, side_b
        )

        if record_round:
            on_frame(iteration + 1, "Crossover · child 1", child_1, side_b)
            on_frame(iteration + 1, "Crossover · child 2", child_2, side_b)

        # Each child gets its own colour mapping before mutation.
        child_1 = harmonise(child_1, edges, side_b, num_colours)
        child_2 = harmonise(child_2, edges, side_b, num_colours)

        if record_round:
            on_frame(iteration + 1, "Harmonisation · child 1", child_1, side_b)
            on_frame(iteration + 1, "Harmonisation · child 2", child_2, side_b)

        child_1 = mutate(child_1, num_colours, pm, rng)
        child_2 = mutate(child_2, num_colours, pm, rng)

        if record_round:
            on_frame(iteration + 1, "Mutation · child 1", child_1, side_b)
            on_frame(iteration + 1, "Mutation · child 2", child_2, side_b)

        best_child, child_score = replace_parent(
            population, index_1, index_2, child_1, child_2, edges
        )

        if record_round:
            on_frame(iteration + 1, "Replacement · child entering population", best_child, side_b)

        # Keep a separate record of the best colouring across all rounds.
        improved = child_score < best_conflicts
        if improved:
            best_colouring = best_child.copy()
            best_conflicts = child_score

        iteration += 1
        if on_frame is not None:
            stage = "Best improved" if improved else "Round complete · best so far"
            on_frame(iteration, stage, best_colouring, None)
        if on_progress is not None:
            on_progress(iteration, best_conflicts)

    if on_frame is not None and iteration:
        on_frame(iteration, "Finished · best candidate across all rounds", best_colouring, None)

    return ColoringSolution(
        coloring=best_colouring,
        recursions=None,
        elapsed=perf_counter() - start_time,
        iterations=iteration,
        conflicts=best_conflicts,
        seed=seed
    )