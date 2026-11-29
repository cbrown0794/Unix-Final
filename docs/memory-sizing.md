# Memory Sizing

## Testing

During testing, the first out of memory error occured with 4 GB of memory allocated. Though 4 GB of memory was enough for the models to run in previous testing, something occurred between then and now that made the model run out of memory in this run. The most likely cause was a switch from a named Docker volume `/ollama-models` to a bind mount `/mount`. The memory information was saved immediately after crashing for analysis. After increasing to 6 GB of memory, the prompt ran cleanly.

## Calculations

> ***Symbols:*** $M$ total process memory, $W$ weights, $C_{KV}$ KV cache, $B$ runtime buffer, $L$ layers, $H_{KV}$ KV heads, $H_{dim}$ head dimension, $b$ bytes per value, $X$ context length, $R$ number of parallel requests

The equation used to calculate total process memory in our use case:

$M = W + C_{KV} + B$

To calculate $W$, we can use the model buffer lines from our evidence.

$W = 618.98 + 1299.38\\= 1918.36\ \mathrm{MiB}$

To calculate $C_{KV}$, we can use numbers from the model's architecture:

$C_{KV} = 2 \cdot L \cdot H_{KV} \cdot H_{dim} \cdot b \cdot X \cdot R\\= 2 \cdot 28 \cdot 8 \cdot 128 \cdot 2 \cdot 4096 \cdot 1\\=448.00\ \mathrm{MiB}$

$B$ can be parsed directly from logs.

$B = 82.02\ \mathrm{MiB}$

We are left with

$M = 1918.36 + 448.00 + 82.02\\= 2448.38\ \mathrm{MiB}$

Comparing the calculated value of $2448.38\ \mathrm{MiB}$ to our measured value of $2558.30\ \mathrm{MiB}$, there is still memory space unaccounted for in our formula: $109.92\ \mathrm{MiB}$, or 4.3% of the memory space. This is most likely caused by the overhead of Ollama, as our formulas only calculate the memory cost of running the LLM.

## Analysis

In progress