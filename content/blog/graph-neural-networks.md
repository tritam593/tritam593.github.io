---
title: "A Gentle Introduction to Graph Neural Networks"
date: 2026-11-25
description: "How message passing lets neural networks learn graph structure."
tags: [Graph Neural Networks, Deep Learning]
---
A graph consists of nodes and edges. In a Graph Neural Network (GNN), each node updates its representation by aggregating information from its neighbors.

A generic message-passing layer is:

$$
h_v^{(l+1)} = \phi\left(h_v^{(l)},
\operatorname{AGG}\{\psi(h_v^{(l)},h_u^{(l)},e_{uv}):u\in\mathcal{N}(v)\}\right)
$$

Here, \(h_v^{(l)}\) is the representation of node \(v\) at layer \(l\), and \(\mathcal{N}(v)\) is its neighborhood.
