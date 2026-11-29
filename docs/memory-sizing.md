# Memory Sizing

## Testing

Testing consisted of a container with a small amount of memory allocated, which caused an expected crash due to OOM. The out of memory error occured with 2 GiB of memory allocated. The memory information was saved immediately after crashing for analysis. A clean run's anon memory and data were also logged for comparisons in our calculation.

## Calculations

> ***Symbols:*** $M_{total}$ total process memory, $M_{LLM}$ LLM process memory, $M_{embed}$ embedding process memory, $W$ weights, $C_{KV}$ KV cache, $B$ runtime buffer, $L$ layers, $H_{KV}$ KV heads, $H_{dim}$ head dimension, $b$ bytes per value, $X$ context length, $R$ number of parallel requests

We can calculate total process memory in our use case using the equation:

$M_{total} = M_{LLM} + M_{embed}$

We can calculate the LLM process memory in our use case using the equation:

$M_{LLM} = W + C_{KV} + B$

To calculate $W$, we can use the model buffer lines from our evidence:

$W = 618.98 + 1299.38\\= 1918.36\ \mathrm{MiB}$

To calculate $C_{KV}$, we can use numbers from the model's architecture:

$C_{KV} = 2 \cdot L \cdot H_{KV} \cdot H_{dim} \cdot b \cdot X \cdot R\\= 2 \cdot 28 \cdot 8 \cdot 128 \cdot 2 \cdot 4096 \cdot 1\\=448.00\ \mathrm{MiB}$

$B$ can be parsed directly from logs:

$B = 82.02\ \mathrm{MiB}$

We are left with:

$M_{LLM} = 1918.36 + 448.00 + 82.02\\= 2448.38\ \mathrm{MiB}$

Comparing the calculated value of $2448.38\ \mathrm{MiB}$ to our measured `anon` value of $2558.30\ \mathrm{MiB}$, there is still memory space unaccounted for in our formula: $109.92\ \mathrm{MiB}$, or 4.3% of the measured memory space. This is most likely caused by the overhead of Ollama, as the formulas only calculate the memory cost of running the LLM.

Similar to the LLM memory, we can calculate the embedding memory using the equation:

$M_{embed} = W + B$

We remove $C_{KV}$ from the equation because our embedding model's log does not show evidence of any KV caching buffer.

$W = 260.86\ \mathrm{MiB}$

$B = 110.05\ \mathrm{MiB}$

We are left with:

$M_{embed} = 260.86 + 110.05\\= 370.91\ \mathrm{MiB}$

Comparing the calculated value of $370.91\ \mathrm{MiB}$ to our measured `anon` value of $387.25\ \mathrm{MiB}$ there is still memory space unaccounted for in our formula: $16.34\ \mathrm{MiB}$, or 4.2% of the measured memory space. This is again most likely caused by the overhead of Ollama, and this claim is supported by the fact that the percent of memory space unaccounted for in the formula is nearly the same between both calculations.

With both the LLM and embedding memory calculated, we can calculate the total memory usage:

$M_{total} = 2448.38 + 370.91\\= 2819.29\ \mathrm{MiB}\\= 2.75\ \mathrm{GiB}$

## Analysis

Because the prompt ran out of memory with only 2 GiB of memory and our fixed memory costs are ~2.75 GiB, we can deduce that our memory limit needs to be met for the prompts to run cleanly. Who would have guessed?

## Memory Limits

To more finely understand the memory cost, a script was generated using Claude Sonnet 5.5 (Anthropic's Generative AI) and reviewed by Sutton Wilterdink; the initial script was edited to save results to `docs/evidence/memory/rag-flow-tests/` and to use a variable `$mem` for easier testing.

| Memory Limit | Passed? | Unused Memory |
| --- | --- | --- |
| 2.0 GiB | No | - |
| 2.8 GiB | No | - |
| 3.0 GiB | Yes | 11.59 MiB |
| 3.5 GiB | Yes | 517.02 MiB |
| 4.0 GiB | Yes | 1,134.69 MiB |

Though the lowest memory limit that passed the test was 3.0 GiB, the excess memory leaves a very small margin of error that could potentially lead to crashes if combined with a larger overhead. 4.0 GiB left more than 1 GiB of unused memory, which leaves significantly less memory budget for other processes. Alternatively, the 3.5 GiB memory limit left 14.4% of its limit unused, keeping only 0.5 GiB of unused memory while keeping the memory padding reasonable.

## Conclusion

While calculated memory costs sit around 2.75 GiB of used memory, the calculated memory cost does not perfectly reflect the actual memory cost of running the models. In practice, a memory limit of 3.5 GiB struck a good balance between padding for the memory limit and reducing idle resources.