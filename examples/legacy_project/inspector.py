# Synthetic legacy fixture. It is never executed by BitShift.
import bittensor as bt
from bittensor import AsyncSubtensor
def inspect():
    sub = bt.Subtensor(network="finney")
    graph = sub.metagraph(3)
    graph.sync(block=123)
    scores = graph.I
    endpoints = graph.axons
    subnets = sub.get_all_subnets_info()
    height = sub.get_current_block()
    return scores, endpoints, subnets, height
def manual_review_only(client_wallet):
    network = bt.Subtensor()
    network.set_weights(client_wallet)
async def legacy_async():
    async with AsyncSubtensor() as client:
        return await client.neurons_lite(3)
