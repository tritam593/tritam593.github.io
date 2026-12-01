---
title: "Understanding Attention Mechanisms"
date: 2026-12-01
description: "A concise introduction to scaled dot-product attention."
tags: [Deep Learning, NLP, Transformers]
---
Attention lets a model select relevant information from a sequence.

For query \(Q\), key \(K\), and value \(V\), scaled dot-product attention is:

$$
\operatorname{Attention}(Q,K,V)=
\operatorname{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V
$$

Here, \(d_k\) is the key dimension. The scaling term prevents dot products from becoming too large.

```python
# Compute scaled dot-product attention.
scores = query @ key.transpose(-2, -1) / math.sqrt(key.size(-1))
weights = scores.softmax(dim=-1)
output = weights @ value
```
