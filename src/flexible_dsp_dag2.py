import networkx as nx
import random as rnd
from math import ceil
from matplotlib import pyplot as plt


def generate_flexible_dsp_dag(
    num_sources: int = 2,
    num_sinks: int = 2,
    num_internal_nodes: int = 8,
    shape: str = "balanced",  # balanced, deep, wide, front, back, alternating
    compute_range: list | None = None,
    bandwidth_range: list | None = None,
    skip_layers: bool = True,
    seed: int = 42
) -> tuple[nx.DiGraph, list, list]:
    """
    Generate a scalable DSP DAG with structured layers, reproducible with seed.
    Returns:
        G: nx.DiGraph
        sources: list of source node names
        sinks: list of sink node names
    """

    rng = rnd.Random(seed)
    G = nx.DiGraph()

    # --- 1. Create sources and sinks ---
    sources = [f"so{i}" for i in range(num_sources)]
    sinks = [f"si{i}" for i in range(num_sinks)]
    G.add_nodes_from(sources + sinks)

    # --- 2. Determine number of layers based on shape ---
    if shape == "balanced":
        num_layers = max(2, round(num_internal_nodes ** 0.5))
        min_fanout, max_fanout = 1, 3
    elif shape == "deep":
        num_layers = max(3, num_internal_nodes // 2)
        min_fanout, max_fanout = 1, 2
    elif shape == "wide":
        num_layers = max(2, ceil(num_internal_nodes / 10))
        min_fanout, max_fanout = 2, 5
    elif shape == "front":
        num_layers = max(2, num_internal_nodes // 4)
        min_fanout, max_fanout = 1, 4
    elif shape == "back":
        num_layers = max(2, num_internal_nodes // 4)
        min_fanout, max_fanout = 1, 4
    elif shape == "alternating":
        num_layers = max(4, num_internal_nodes // 5)
        min_fanout, max_fanout = 1, 4
    else:  # default to balanced
        num_layers = max(2, round(num_internal_nodes ** 0.5))
        min_fanout, max_fanout = 1, 3

    # --- 3. Split internal nodes into layers ---
    internal_nodes = [f"n{i}" for i in range(num_internal_nodes)]
    layers = []
    N = num_internal_nodes
    L = num_layers

    if shape == "balanced":
        base = N // L
        remainder = N % L
        sizes = [base + (1 if i < remainder else 0) for i in range(L)]

    elif shape == "deep":
        sizes = [1] * (L - 1)
        sizes.append(N - sum(sizes))

    elif shape == "wide":
        base = N // L
        remainder = N % L
        sizes = [base] * L
        sizes[0] += remainder

    elif shape == "front":
        weights = list(range(L, 0, -1))
        total_weight = sum(weights)
        sizes = [max(1, N * w // total_weight) for w in weights]
        while sum(sizes) < N:
            sizes[0] += 1
        while sum(sizes) > N:
            sizes[0] -= 1

    elif shape == "back":
        weights = list(range(1, L + 1))
        total_weight = sum(weights)
        sizes = [max(1, N * w // total_weight) for w in weights]
        while sum(sizes) < N:
            sizes[-1] += 1
        while sum(sizes) > N:
            sizes[-1] -= 1

    elif shape == "alternating":
        avg = N // L
        sizes = [avg * 2 if i % 2 == 0 else max(1, avg // 2) for i in range(L)]
        while sum(sizes) < N:
            max_idx = sizes.index(max(sizes))
            sizes[max_idx] += 1
        while sum(sizes) > N:
            max_idx = sizes.index(max(sizes))
            sizes[max_idx] -= 1
    else:
        # fallback to balanced
        base = N // L
        remainder = N % L
        sizes = [base + (1 if i < remainder else 0) for i in range(L)]

    start = 0
    print(sizes)
    for size in sizes:
        layers.append(internal_nodes[start:start + size])
        start += size

    # Add internal nodes
    for layer in layers:
        G.add_nodes_from(layer)

    # Track out-degree per node
    out_degree = {n: 0 for n in G.nodes()}

    # --- 4. Connect sources to first layer ---
    first_layer = layers[0]
    for s in sources:
        fanout_actual = rng.randint(min(min_fanout, len(first_layer)), min(max_fanout, len(first_layer)))
        targets = rng.sample(first_layer, fanout_actual)
        for t in targets:
            G.add_edge(s, t)
            out_degree[s] += 1

    # --- 5. Connect internal layers ---
    for i, layer in enumerate(layers):
        if i < len(layers) - 1:
            downstream_nodes = [n for l in layers[i + 1:] for n in l]
            for u in layer:
                available = [v for v in downstream_nodes if v not in G.successors(u)]
                remaining = max_fanout - out_degree[u]
                if remaining > 0 and available:
                    fanout_actual = rng.randint(min(min_fanout, remaining), min(len(available), remaining))
                    targets = rng.sample(available, fanout_actual)
                    for v in targets:
                        G.add_edge(u, v)
                        out_degree[u] += 1
                # Optional skip-layer connection
                if skip_layers and len(layers) > 2 and i < len(layers) - 2:
                    skip_targets = [v for l in layers[i + 2:] for v in l if v not in G.successors(u)]
                    remaining = max_fanout - out_degree[u]
                    if remaining > 0 and skip_targets:
                        skip_fanout = rng.randint(0, min(1, remaining))
                        for v in rng.sample(skip_targets, skip_fanout):
                            G.add_edge(u, v)
                            out_degree[u] += 1

    # --- 6. Connect last layer to sinks ---
    last_layer = layers[-1]
    for i, u in enumerate(last_layer):
        available_sinks = [s for s in sinks if s not in G.successors(u)]
        if available_sinks:
            target = available_sinks[i % len(available_sinks)]
            G.add_edge(u, target)

    all_possible_predecessors = [n for n in G.nodes() if n not in sinks]

    for s in sinks:
        if G.in_degree(s) == 0:
            u = rng.choice(all_possible_predecessors)
            G.add_edge(u, s)

    # --- 7. Ensure all nodes have at least one predecessor ---
    for i, layer in enumerate(layers):
        prev_nodes = sources if i == 0 else sources + [n for l in layers[:i] for n in l]
        for node in layer:
            if G.in_degree(node) == 0:
                pred = rng.choice(prev_nodes)
                G.add_edge(pred, node)

    return G, sources, sinks



if __name__ == "__main__":
    G, source, sink = generate_flexible_dsp_dag(2,2,8,'deep',)
    print(G.nodes())
    for u, v in G.edges():
        print(f"{u},{v}")
    #pos = nx.spring_layout(G)
    pos = nx.planar_layout(G)
    print(G.nodes(data=("RC")))
    print(G.edges(data=("bandwidth")))
    nx.draw(G, pos=pos, with_labels=True, node_size=500)
    plt.show()
