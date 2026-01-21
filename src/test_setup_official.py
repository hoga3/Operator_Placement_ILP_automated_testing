from flexible_dsp_dag2 import generate_flexible_dsp_dag
import networkx as nx
import logging
from amplpy import AMPL, AMPLException
import random as rnd
import time
import os
import shutil



if __name__ == "__main__":

    def write_dat_dag(filename, graph: nx.DiGraph, bandwidth: bool, sources: list, sinks: list,
                      fixed_mapping: list, fixed: bool):
        with open(filename, 'w') as f:
            f.write("set DSP_NODES := " + "".join(f"{node}\t" for node in graph.nodes()) + " ;\n")
            f.write("set EDGES_DSP := " + "".join(f"({u},{v})\t" for u, v in graph.edges()) + " ;\n")
            f.write("set Sources := " + "".join(f"{source}\t" for source in sources) + " ;\n")
            f.write("set Sinks := " + "".join(f"{sink}\t" for sink in sinks) + " ;\n")
            if fixed:

                f.write("param FIXED_MAPPING := " + "".join(f"{source} {rss_node}\t" for source, rss_node in fixed_mapping) + " ;\n")
            f.write("param R_i := " + "".join(f"{node} {graph.nodes[node]['R_i']}\t" for node in graph.nodes()) + " ;\n")
            f.write("param RC := " + "".join(f"{node} {graph.nodes[node]['RC']}\t" for node in graph.nodes()) + " ;\n")

            if bandwidth:
                f.write("param Bandwidth_DSP := " + "".join(
                    f"[{i},{j}] {graph.edges[i, j]['Bandwidth']}\t " for i, j in graph.edges()) + " ;\n")


    def write_dat_rss(filename, graph: nx.DiGraph, bandwidth:bool):
        with open(filename, 'a') as f:
            f.write("set RES_NODES := " + "".join(f"{node}\t" for node in graph.nodes()) + " ;\n")
            f.write("set EDGES_RES := " + "".join(f"({u},{v})\t({v},{u})\t" for u, v in graph.edges()) + " ;\n")
            f.write("param AC := " + "".join(f"{node} {graph.nodes[node]['AC']}\t" for node in graph.nodes()) + " ;\n")
            f.write("param S_u := " + "".join(f"{node} {graph.nodes[node]['S_u']}\t" for node in graph.nodes()) + " ;\n")
            f.write("param d := " + "".join(f"[{u},{v}] {graph.edges[u,v]['d']}\t[{v},{u}] {graph.edges[u,v]['d']} \t" for u, v in graph.edges()) + " ;\n")
            if bandwidth:
                f.write("param Bandwidth_RES := " + "".join(
                    f"[{u},{v}] {graph.edges[u, v]['Bandwidth']}\t[{v},{u}] {graph.edges[u, v]['Bandwidth']}\t" for u, v in graph.edges()) + " ;\n")



    logging.basicConfig(filename='../tests/ampl_final2.log', level=logging.DEBUG, filemode='a', format='%(message)s' )
    ampl = AMPL()
    ampl.set_option('solver', 'cplex')
    ampl.setOption('cplex_options', 'timelimit=3600 nodefiledir=/tmp nodefile=2')



    models_band = {
        "resp_no_fixed_bandwidth": "../mods/Response_Time_no_fixed_nodes_bandwidth.mod", #need to create
        "resp_fixed_sink_source_bandwidth": "../mods/Respnse_Timme_Sink_Source_fixed_bandwidth.mod"
    }
    models = {
        "resp_sink_source_fixed": "../mods/Response_Time_Sink_Source_fixed.mod",
        "resp_no_fixed_nodes": "../mods/Respionse_Time_no_fixed_nodes.mod"
    }

    seed = 42
    bandwidth_req = [[10, 30, 50], [60, 150, 250]]  # , [300, 500, 700] required bandwidth on the edge
    req_resources = [1, 2]  # RC required resources for operator
    execution_time = 1  # R_i execution time per data unit
    bandwidth_req_percentile = [.3, .5, .2]

    node_RSS = [20, 50]  # [5, 10, 15, 20, 50, 100, 200, 300]               # number of rss graph nodes
    holm_connection = 2  # int of connections per inserted node
    holm_cluster = 0.3  # float for cluster probability
    processing_speedup = 1.0  # S_u speedup value compared to a reference processor
    avail_resources = 2  # [[1],[2],[1,2]]        # available resources per rss node
    latency = [10, 20, 30]  # [(1, 10), (1, 30), (1, 50)]  # latency per edge param d
    latency_percentile = [.3, .5, .2]
    bandwidth_avail = [[50, 100, 200], [200, 800, 1500]]  # , [1000, 5000, 10000] available bandwidth between nodes
    bandwidth_avail_percentile = [.3, .5, .2]

    dag_type = [
        {"id": "balanced", "source": 1, "sink": 1, "nodes": 4},
        {"id": "wide", "source": 1, "sink": 1, "nodes": 4},
        {"id": "deep", "source": 1, "sink": 1, "nodes": 4},
        {"id": "balanced", "source": 1, "sink": 1, "nodes": 8},  # test balanced mode on 10,20,50 dag
        {"id": "balanced", "source": 2, "sink": 2, "nodes": 16},
        {"id": "balanced", "source": 1, "sink": 3, "nodes": 6},  # test sink heavy
        {"id": "balanced", "source": 3, "sink": 1, "nodes": 6},  # test source heavy
        {"id": "balanced", "source": 2, "sink": 2, "nodes": 6},
        {"id": "balanced", "source": 1, "sink": 5, "nodes": 14},  # test sink heavy
        {"id": "balanced", "source": 5, "sink": 1, "nodes": 14},  # test source heavy
        {"id": "balanced", "source": 4, "sink": 4, "nodes": 12},  # test input heavy
        {"id": "deep", "source": 1, "sink": 1, "nodes": 8},  # test deep mode on 10,20,50 dag
        {"id": "deep", "source": 2, "sink": 2, "nodes": 16},\
        {"id": "wide", "source": 1, "sink": 1, "nodes": 8},  # test wide mode on 10,20,50 dag
        {"id": "wide", "source": 2, "sink": 2, "nodes": 16},
        {"id": "front", "source": 1, "sink": 1, "nodes": 8},  # test front mode on 10,20,50 dag
        {"id": "front", "source": 2, "sink": 2, "nodes": 16},
        {"id": "back", "source": 1, "sink": 1, "nodes": 8},  # test back mode on 10,20,50 dag
        {"id": "back", "source": 2, "sink": 2, "nodes": 16},
        {"id": "alternating", "source": 1, "sink": 1, "nodes": 8},  # test alternating mode on 10,20,50 dag
        {"id": "alternating", "source": 2, "sink": 2, "nodes": 16},
    ]

    alr_done = False
    bandwidth = False
    fixed = False
    rnd.seed(seed)


    # iterate over the rss nodes
    """
    Generate the Rss graphs and seed them with their parameters
    """
    band_avail_graphs = []
    for node_rss in node_RSS:
        seeded = False
        G1 = nx.powerlaw_cluster_graph(node_rss, holm_connection, holm_cluster, seed=42)
        edges1 = list(G1.edges(data=True))
        total_edges = len(edges1)
        counts = [int(total_edges * p) for p in latency_percentile]
        counts[-1] = total_edges - sum(counts[:-1])
        delay_pool = []
        for val, count in zip(latency, counts):
            delay_pool.extend([val] * count)
        rnd.shuffle(delay_pool)
        for (u, v, d), delay in zip(edges1, delay_pool):
            d['d'] = delay

        for i, d in G1.nodes(data=True):
            d['S_u'] = processing_speedup
            d['AC'] = avail_resources
        G1_copy = G1.copy()
        if not seeded:
            band_avail = bandwidth_avail[0]
            edges2 = list(G1_copy.edges(data=True))
            total_edges = len(edges2)
            counts = [int(total_edges * p) for p in bandwidth_avail_percentile]
            counts[-1] = total_edges - sum(counts[:-1])
            bandwidth_req_pool = []
            for val, count in zip(band_avail, counts):
                bandwidth_req_pool.extend([val] * count)
            rnd.shuffle(bandwidth_req_pool)
            for (u, v, d), bandwidth_r in zip(G1_copy.edges(data=True), bandwidth_req_pool):
                d['Bandwidth'] = bandwidth_r
            band_avail_graphs.append(G1_copy)
            seeded = True


        for i in range(len(bandwidth_avail) - 1):
            old_bandwidth = sorted({data["Bandwidth"] for _, _, data in band_avail_graphs[-1].edges(data=True)})
            mapping = dict(zip(old_bandwidth, bandwidth_avail[i + 1]))
            G1_copy1 = band_avail_graphs[-1].copy()
            for u, v, data in G1_copy1.edges(data=True):
                data["Bandwidth"] = mapping[data["Bandwidth"]]
            band_avail_graphs.append(G1_copy1)

    """
    Generate all DAG-combinations with different parameters on the 4 models

    """

    for dag in dag_type:
        G2, DSP_sources, DSP_sinks = generate_flexible_dsp_dag(dag["source"], dag["sink"], dag["nodes"], dag["id"])
        execution_time = {node: 1 for node in G2.nodes()}
        nx.set_node_attributes(G2, execution_time, "R_i")
        dag_types = dag["id"]
        dag_node = dag["nodes"]
        dag_source = dag["source"]
        dag_sink = dag["sink"]

        bandwidth_pairing_graphs = []

        band_req_graphs = []

        # Assign Bandwidth to the Garaph
        G2_copy = G2.copy()
        edges2 = list(G2_copy.edges(data=True))
        total_edges = len(edges2)
        counts = [int(total_edges * p) for p in bandwidth_req_percentile]
        counts[-1] = total_edges - sum(counts[:-1])
        bandwidth_req_pool = []
        for val, count in zip(bandwidth_req[0], counts):
            bandwidth_req_pool.extend([val] * count)
        rnd.shuffle(bandwidth_req_pool)
        for (u, v, d), bandwidth_r in zip(G2_copy.edges(data=True), bandwidth_req_pool):
            d['Bandwidth'] = bandwidth_r
        band_req_graphs.append(G2_copy)


        # generate new bandwidth types on same graph with same distribution. just change lowest value with new lowest and so on
        for i in range(len(bandwidth_req) - 1):

            old_bandwidth = sorted({data["Bandwidth"] for _, _, data in band_req_graphs[-1].edges(data=True)})

            mapping = dict(zip(old_bandwidth, bandwidth_req[i + 1]))

            G2_copy2 = band_req_graphs[-1].copy()
            for u, v, data in G2_copy2.edges(data=True):
                data["Bandwidth"] = mapping[data["Bandwidth"]]

            band_req_graphs.append(G2_copy2)

        band_req_graphs_plus_req_compute = []

        # fill the list of bandwidth with req rss derivatives

        for i in band_req_graphs:
            for req in req_resources:

                i_copy = i.copy()
                for j, d in i_copy.nodes(data=True):
                    d['RC'] = req
                ban = sorted({data["Bandwidth"] for _, _, data in i_copy.edges(data=True)})
                band_req_graphs_plus_req_compute.append(i_copy)

        fixed_mapping = []
        current_len_rss_graph = 0
        pre_len_rss_graph = 0

        for G1 in band_avail_graphs:
            if len(G1.nodes()) > current_len_rss_graph:
                current_len_rss_graph = len(G1.nodes())
                fixed_mapping = []
                candidates = list(G1.nodes())
                AC_working = {node: G1.nodes[node]['AC'] for node in G1.nodes()}
                source_nodes = set()  # nodes currently hosting sources
                sink_nodes = set()  # nodes currently hosting sinks

                for source1 in DSP_sources:
                    req = 2
                    valid_source_map = [node for node in candidates if
                                        node not in sink_nodes and req <= AC_working[node]]

                    choosen = rnd.choice(valid_source_map)
                    fixed_mapping.append((source1, choosen))
                    AC_working[choosen] -= req
                    source_nodes.add(choosen)

                for sink1 in DSP_sinks:
                    req = 2
                    valid_sink_map = [node for node in candidates if
                                      node not in source_nodes and req <= AC_working[node]]
                    choosen = rnd.choice(valid_sink_map)
                    fixed_mapping.append((sink1, choosen))
                    AC_working[choosen] -= req
                    sink_nodes.add(choosen)

            for i, DSP in enumerate(band_req_graphs_plus_req_compute):
                req_rss = DSP.nodes(data=True)
                req_rss = req_rss['so0']["RC"]

                if len(DSP.nodes()) * req_rss <= len(G1.nodes()) * 2:
                    if i < len(req_resources) and current_len_rss_graph > pre_len_rss_graph:
                        dat_file = f"../tests/test1/resp_sink_source_fixed_{len(G1.nodes())}_{dag_types}_{dag_node}_{dag_source}_{dag_sink}_{req_rss}"
                        write_dat_dag(dat_file, DSP, False, DSP_sources, DSP_sinks, fixed_mapping, True)
                        write_dat_rss(dat_file, G1, False)
                        dat_file = f"../tests/test1/resp_no_fixed_nodes_{len(G1.nodes())}_{dag_types}_{dag_node}_{dag_source}_{dag_sink}_{req_rss}"
                        write_dat_dag(dat_file, DSP, False, DSP_sources, DSP_sinks, fixed_mapping, False)
                        write_dat_rss(dat_file, G1, False)
                DSP_band = max(sorted({data["Bandwidth"] for _, _, data in DSP.edges(data=True)}))
                RSS_band = max(sorted({data["Bandwidth"] for _, _, data in G1.edges(data=True)}))
                if DSP_band == 50 and dag_types != 'balanced':
                    dat_file = f"../tests/test1/resp_fixed_sink_source_bandwidth_{len(G1.nodes())}_{dag_types}_{dag_node}_{dag_source}_{dag_sink}_{req_rss}_{DSP_band}_{RSS_band}"
                    write_dat_dag(dat_file, DSP, True, DSP_sources, DSP_sinks, fixed_mapping, True)
                    write_dat_rss(dat_file, G1, True)
                    dat_file = f"../tests/test1/resp_no_fixed_bandwidth_{len(G1.nodes())}_{dag_types}_{dag_node}_{dag_source}_{dag_sink}_{req_rss}_{DSP_band}_{RSS_band}"
                    write_dat_dag(dat_file, DSP, True, DSP_sources, DSP_sinks, fixed_mapping, False)
                    write_dat_rss(dat_file, G1, True)
                if dag_types == 'balanced' and DSP_band < RSS_band:
                    dat_file = f"../tests/test1/resp_fixed_sink_source_bandwidth_{len(G1.nodes())}_{dag_types}_{dag_node}_{dag_source}_{dag_sink}_{req_rss}_{DSP_band}_{RSS_band}"
                    write_dat_dag(dat_file, DSP, True, DSP_sources, DSP_sinks, fixed_mapping, True)
                    write_dat_rss(dat_file, G1, True)
                    dat_file = f"../tests/test1/resp_no_fixed_bandwidth_{len(G1.nodes())}_{dag_types}_{dag_node}_{dag_source}_{dag_sink}_{req_rss}_{DSP_band}_{RSS_band}"
                    write_dat_dag(dat_file, DSP, True, DSP_sources, DSP_sinks, fixed_mapping, False)
                    write_dat_rss(dat_file, G1, True)

            pre_len_rss_graph = current_len_rss_graph


    for filename in os.listdir("../tests/test1"):
        parts = filename.split("_")

        if parts[0] == "resp":
            if parts[1] == "no" or parts[1] == "fixed" or parts[1] == "sink":

                if parts[2] == "fixed" or parts[2] == "source" or parts[2] == "nodes":
                    mod = "_".join(parts[:4])
                    remaining = parts[4:]
                else:
                    mod = "_".join(parts[:5])
                    remaining = parts[5:]
        else:
            mod = parts[0]
            remaining = parts[1:]

        rss_nodes = remaining[0]
        dag_types = remaining[1]
        numbers = remaining[2:]
        if len(numbers) == 6:
            dag_nodes, dag_source, dag_sink, req_rss, max_r, max_a = numbers
        else:
            dag_nodes, dag_source, dag_sink, req_rss = numbers
            max_r, max_a = 0,0



        try:
            # Load model and data
            ampl.reset()
            ampl.eval('option solver_reset 1;')
            if "bandwidth" in mod:
                mod_file = models_band[f'{mod}']
            else:
                mod_file = models[f'{mod}']

            ampl.read(mod_file)


            ampl.readData("../tests/test1/"+filename)

            # Capture solver output
            ampl.setOption('print', 1)
            ampl.setOption('solver_msg', 1)

            # Solve
            start_wall = time.time()

            start_cpu = time.process_time()
            ampl.solve()
            end_cpu = time.process_time()
            end_wall = time.time()

            cpu_time = end_cpu - start_cpu
            wall_time = end_wall - start_wall

            R = ampl.get_variable("R").value()

            logging.info(
                f"\n\nSolver output for {mod}, {dag_types}, {dag_nodes}, {dag_source}, {dag_sink}, {req_rss}, {max_a}, {max_r}")
            solve_message = ampl.getValue("solve_message")
            msg = solve_message.lower()
            logging.info(solve_message)
            if "time" in msg and "limit" in msg:
                logging.info("Solve time limit reached")
                logging.info(f"CPU time: {cpu_time}")
                logging.info(f"Wall time: {wall_time} \n\n")
                logging.info(
                    f"MODEL={mod} | OBJ={R} | DAG_TYPE = {dag_types}| NODES_DAG={dag_nodes} | NODE_RSS={rss_nodes} | #SOURCES = {dag_source} | #SINKS={dag_sink} |  RC={req_rss}")

                continue
            if "infeasible" in msg:
                logging.info("Solver reports infeasible model, skipping")
                logging.info(f"CPU time: {cpu_time}")
                logging.info(f"Wall time: {wall_time} \n\n")
                logging.info(
                    f"MODEL={mod} | OBJ={R} | DAG_TYPE = {dag_types}| NODES_DAG={dag_nodes} | NODE_RSS={rss_nodes} | #SOURCES = {dag_source} | #SINKS={dag_sink} |  RC={req_rss}")

                continue
            if "unbounded" in msg:
                logging.info("Solver reports unbounded model, skipping")
                logging.info(f"CPU time: {cpu_time}")
                logging.info(f"Wall time: {wall_time} \n\n")
                logging.info(
                    f"MODEL={mod} | OBJ={R} | DAG_TYPE = {dag_types}| NODES_DAG={dag_nodes} | NODE_RSS={rss_nodes} | #SOURCES = {dag_source} | #SINKS={dag_sink} |  RC={req_rss}")

                continue
            logging.info(f"CPU time: {cpu_time}")
            logging.info(f"Wall time: {wall_time}")

            # Log objective

            logging.info(
                f"MODEL={mod} | OBJ={R} | DAG_TYPE = {dag_types}| NODES_DAG={dag_nodes} | NODE_RSS={rss_nodes} | #SOURCES = {dag_source} | #SINKS={dag_sink} |  RC={req_rss}")

            # Log Node Mappings (x)
            x = ampl.get_variable("x")
            x_dict = x.get_values().to_dict()
            logging.info(f"Node Mapping:\n")
            for (i, j), val in x_dict.items():
                if val > 0.5:
                    logging.info(f"\t {i} -> {j}")

            # Log Edge Mappings (y)
            y = ampl.get_variable("y")
            y_dict = y.get_values().to_dict()
            logging.info(f"Edge Mapping:\n")
            for key, val in y_dict.items():
                if val > 0.5:
                    logging.info(
                        f"\t ({key[0]},{key[1]}) -> ({key[2]},{key[3]})")

            # Log Path Delays
            T = ampl.get_variable("T").get_values()
            logging.info(f"Path Delays (T):\n {T}")

            # Log Max Path Delay R

            logging.info(f"Max Path Delay R = {R}")
            shutil.move("../tests/test1/"+filename, "../tests/test1_done1/"+filename)
        except AMPLException as e:
            logging.error(f"AMPL Exception in {mod},  DAG_TYPE = {dag_types} run: {e}")

        except Exception as e:
            logging.error(f"Unexpected error in {mod}, DAG_TYPE = {dag_types} run: {e}")

        except ValueError as e:
            if "empty range" in str(e):
                logging.error(
                    f"ValueError: empty range for randrange() caught\n"
                    f"Loop variables: model={mod},  DAG_TYPE = {dag_types}, node_rss={rss_nodes}, node_dag={dag_nodes}, "
                    f"source1={dag_source}, sink={dag_sink}, band_req={max_r}, band_avail={max_a}, req_rss={req_rss}"
                )
                continue