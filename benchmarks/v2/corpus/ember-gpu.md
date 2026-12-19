# ember-gpu — synthetic engineering dossier

This is an invented scenario, not a real product or measurement.

## Budget
Ember caps inference allocation at 12.8 GiB on its 16 GiB test card, leaving 3.2 GiB for other workloads.

## Temperature
At 86 C hotspot sustained for 15 seconds, reduce batch from 512 to 256; never change voltage automatically.

## Measurement
Prefill and decode are reported separately. Exclude model load time from kernel throughput, but include it in end-to-end latency.

## Parity
Compare same quantization, inputs, sampling seed and context capacity. Any NaN invalidates the run.

## Queue
One exclusive GPU owner at a time; the lock expires after 12 minutes unless renewed.

## Memory
KV cache uses 6-bit values in this synthetic configuration. The claim is not transferable to another model.

## Driver
Record device vendor, driver version, subgroup capabilities and runtime commit; do not infer support from vendor alone.

## Stop
Abort on three consecutive non-finite outputs or a device-lost error; preserve the first failing input.

