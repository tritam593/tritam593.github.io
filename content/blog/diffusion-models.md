---
title: "Notes on Diffusion Models"
date: 2026-11-18
description: "The forward noising process and reverse denoising intuition."
tags: [Diffusion Models, Generative AI]
---
Diffusion models learn to reverse a gradual corruption process. During training, noise is added to data at different time steps, and a neural network learns to predict that noise.

A common forward process is:

$$
q(x_t\mid x_{t-1}) =
\mathcal{N}(x_t;\sqrt{1-\beta_t}x_{t-1},\beta_t I)
$$

The schedule \(\beta_t\) controls how much noise is introduced at step \(t\).
