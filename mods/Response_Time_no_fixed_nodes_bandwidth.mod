set DSP_NODES;
set RES_NODES;

set EDGES_DSP within DSP_NODES cross DSP_NODES;
set EDGES_RES within RES_NODES cross RES_NODES;




set Sources within DSP_NODES;
set Sinks within DSP_NODES;

param M := 1e6;


param R_i {i in DSP_NODES};
param S_u {u in RES_NODES};
param d {u in RES_NODES, v in RES_NODES};
param AC {RES_NODES};
param RC {DSP_NODES};
param Bandwidth_RES {(u,v) in EDGES_RES}>=0;
param Bandwidth_DSP {(i,j) in EDGES_DSP}>=0;



var start {i in DSP_NODES, u in RES_NODES} binary;
var end {i in DSP_NODES, u in RES_NODES} binary;
var x {i in DSP_NODES, u in RES_NODES} binary;
var y {(i,j) in EDGES_DSP,   (u, v) in EDGES_RES} binary;
var T {DSP_NODES} >= 0;
var R >=0;

minimize MaxDelay: R;


subject to OnlyOneMap{i in DSP_NODES}:
    sum{u in RES_NODES} x[i,u]=1;


subject to OneStart:
    sum{i in Sources, u in RES_NODES} start[i,u] = 1;

subject to OneEnd:
    sum{i in Sinks, u in RES_NODES} end[i,u] = 1;


subject to StartNotEnd {i in (Sources inter Sinks)}:
    sum{u in RES_NODES} (start[i,u] + end[i,u]) <= 1;


subject to StartLinked {i in DSP_NODES, u in RES_NODES}:
    start[i,u] <= x[i,u];

subject to EndLinked {i in DSP_NODES, u in RES_NODES}:
    end[i,u] <= x[i,u];

subject to BandwidthLimit {(u,v) in EDGES_RES}:
    sum {(i,j) in EDGES_DSP} Bandwidth_DSP[i,j] * y[i,j,u,v] <= Bandwidth_RES[u,v];



# limmit the processing power of each RES_NODE to AC[u] (available resources), with the sum over the RC[i] (required resources)
subject to FixedResources {u in RES_NODES}:
    sum{i in DSP_NODES} RC[i] * x[i,u] <= AC[u];

subject to FlowConservation {(i,j) in EDGES_DSP, n in RES_NODES}:
    (sum {(n,v) in EDGES_RES} y[i,j,n,v]) - (sum {(u,n) in EDGES_RES} y[i,j,u,n]) = x[i,n] - x[j,n];

subject to OutDeg {(i,j) in EDGES_DSP, n in RES_NODES}:
    sum {(n,v) in EDGES_RES} y[i,j,n,v] <= 1;
subject to InDeg {(i,j) in EDGES_DSP, n in RES_NODES}:
    sum {(v,n) in EDGES_RES} y[i,j,v,n] <= 1;

# this need to be tested and verified if neccessary to set sources to 0
subject to SourceZero {i in DSP_NODES, u in RES_NODES}:
    T[i] <=  M * (1 - start[i,u]);

subject to Speedup {(i,j) in EDGES_DSP}:
    T[j] >= T[i] + sum{u in RES_NODES}(R_i[i]/S_u[u] * x[i, u]) + sum{(u, v) in EDGES_RES }(d[u,v] * y[i,j,u,v]);

subject to EndTiming {i in DSP_NODES}:
    R >= T[i] + sum{u in RES_NODES} R_i[i]/S_u[u] * x[i, u];

