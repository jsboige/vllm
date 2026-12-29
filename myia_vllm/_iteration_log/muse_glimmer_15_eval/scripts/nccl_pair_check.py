"""Two healthy cards talk over NCCL: all-reduce, then a send/receive like a pipeline stage.

Run inside the engine image, before moving the service, with about 1 GB free per card.
Exit 0 when both ranks agree on the values, else a traceback.
"""

import os
import time

import torch
import torch.distributed as dist
import torch.multiprocessing as mp


def run(rank: int) -> None:
    os.environ.update(MASTER_ADDR="127.0.0.1", MASTER_PORT="29533")
    torch.cuda.set_device(rank)
    dist.init_process_group("nccl", rank=rank, world_size=2)
    x = torch.full((1024,), float(rank + 1), device="cuda")
    dist.all_reduce(x)
    assert x[0].item() == 3.0, x[0].item()
    mb = 64
    buf = torch.full((mb * 256 * 1024,), float(rank + 7), device="cuda")
    dist.barrier()
    t0 = time.time()
    for _ in range(8):
        if rank == 0:
            dist.send(buf, 1)
        else:
            dist.recv(buf, 0)
    torch.cuda.synchronize()
    dist.barrier()
    dt = time.time() - t0
    assert buf[0].item() == 7.0, buf[0].item()
    print(f"rank {rank}: OK bus={torch.cuda.get_device_properties(rank).pci_bus_id} {8 * mb / dt:.0f} MB/s", flush=True)
    dist.destroy_process_group()


if __name__ == "__main__":
    mp.spawn(run, nprocs=2)
