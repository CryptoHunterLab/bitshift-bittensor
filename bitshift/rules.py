"""Curated rules derived from the official Bittensor v11 migration guide.

Identifiers are version-specific; suggestions describe the documented migration
direction rather than attempting semantic or transaction rewrites.
"""
from dataclasses import dataclass

DOC = "https://www.bittensor.com/docs/migration"
@dataclass(frozen=True)
class Rule:
    severity: str
    group: str
    hint: str
    section: str

def read(hint, section="reading-chain-state"):
    return Rule("high", "read_api", hint, section)

def review(hint, section="the-metagraph"):
    return Rule("medium", "semantic_change", hint, section)

def removed(hint, section="connecting"):
    return Rule("high", "removed_api", hint, section)

READS = {
    "get_balance": read("Use the balances.get namespace method; verify the Balance result and units.", "balances-and-stake"),
    "get_balances": read("Use balances.get_many with a collection of addresses; check return shape.", "balances-and-stake"),
    "get_existential_deposit": read("Use balances.existential_deposit.", "balances-and-stake"),
    "get_stake_info_for_coldkey": read("Review staking.stake_for_coldkey and its typed positions.", "balances-and-stake"),
    "get_stake_info_for_coldkeys": read("Review staking.stake_for_coldkeys and typed position results.", "balances-and-stake"),
    "get_staking_hotkeys": read("Move to staking.staking_hotkeys.", "balances-and-stake"),
    "get_auto_stakes": read("Review staking.auto_stake_all.", "balances-and-stake"),
    "all_subnets": read("Use subnets.all and check typed SubnetInfo records.", "subnets-and-hyperparameters"),
    "get_all_subnets_info": read("Use subnets.all and check typed SubnetInfo records.", "subnets-and-hyperparameters"),
    "get_subnet_info": read("Use subnets.info; check the result type.", "subnets-and-hyperparameters"),
    "subnet": read("Use subnets.info for the old subnet-information lookup.", "subnets-and-hyperparameters"),
    "get_total_subnets": read("Derive the count from subnets.all.", "subnets-and-hyperparameters"),
    "get_all_subnets_netuid": read("Derive subnet identifiers from subnets.all.", "subnets-and-hyperparameters"),
    "subnet_exists": read("Review subnets.subnet and its absent-result behavior.", "subnets-and-hyperparameters"),
    "get_subnet_hyperparameters": read("Use subnets.subnet_hyperparameters.", "subnets-and-hyperparameters"),
    "get_subnet_burn_cost": read("Use subnets.subnet_registration_cost for a read-only quote.", "subnets-and-hyperparameters"),
    "get_subnet_reveal_period_epochs": read("Use hyperparameters.reveal_period.", "subnets-and-hyperparameters"),
    "get_mechanism_count": read("Use subnets.mechanism_count.", "subnets-and-hyperparameters"),
    "get_mechanism_emission_split": read("Use subnets.mechanism_emission_split.", "subnets-and-hyperparameters"),
    "blocks_since_last_step": read("Review epochs.blocks_since_last_step.", "subnets-and-hyperparameters"),
    "blocks_until_next_epoch": read("Review epochs.blocks_until_next_epoch.", "subnets-and-hyperparameters"),
    "blocks_since_last_update": read("Review epochs.blocks_since_last_update.", "subnets-and-hyperparameters"),
    "get_next_epoch_start_block": read("Review epochs.get_next_epoch_start_block.", "subnets-and-hyperparameters"),
    "get_uid_for_hotkey_on_subnet": read("Use neurons.uid and check absent-result handling.", "neurons-registration-delegates"),
    "get_netuids_for_hotkey": read("Use neurons.netuids_for_hotkey.", "neurons-registration-delegates"),
    "get_hotkey_owner": read("Use neurons.hotkey_owner.", "neurons-registration-delegates"),
    "get_owned_hotkeys": read("Use neurons.owned_hotkeys.", "neurons-registration-delegates"),
    "neurons_lite": read("Use neurons.all with the lite option.", "neurons-registration-delegates"),
    "neurons": read("Use the neurons namespace and its all method.", "neurons-registration-delegates"),
    "neuron_for_uid": read("Fetch a subnet metagraph and use its neuron lookup.", "neurons-registration-delegates"),
    "get_delegates": read("Use delegation.delegates.", "neurons-registration-delegates"),
    "get_delegate_by_hotkey": read("Use delegation.delegate.", "neurons-registration-delegates"),
    "get_delegated": read("Use delegation.delegated.", "neurons-registration-delegates"),
    "get_delegate_take": read("Review delegation.delegate_take and its units.", "neurons-registration-delegates"),
    "query_identity": read("Use identity.identity.", "neurons-registration-delegates"),
    "get_all_commitments": read("Use subnets.commitments.", "neurons-registration-delegates"),
    "get_timestamp": read("Use the timestamp method and verify async vs blocking behavior.", "chain-blocks-and-the-rest"),
    "get_current_block": read("Use the documented block property or async block method.", "chain-blocks-and-the-rest"),
    "get_block_hash": read("Review block_info and its typed block data.", "chain-blocks-and-the-rest"),
    "get_block_info": read("Review block_info and its typed block data.", "chain-blocks-and-the-rest"),
    "metagraph": read("Use subnets.metagraph. The graph is now a collection of per-neuron records.", "the-metagraph"),
    "weights": review("The weights namespace returns nested maps with normalized values. Review consumer shape and units.", "subnets-and-hyperparameters"),
    "bonds": review("The bonds namespace returns normalized nested maps. Review consumer shape and units.", "subnets-and-hyperparameters"),
    "get_stake": read("Review staking.get and typed Balance units.", "balances-and-stake"),
    "get_subnet_price": read("Review prices.alpha_price and explicit units.", "subnets-and-hyperparameters"),
    "get_subnet_prices": read("Review prices.alpha_prices and explicit units.", "subnets-and-hyperparameters"),
}
MODULE = {
    "AsyncSubtensor": removed("Use the unified Subtensor async context manager; do not mechanically remove await."),
    "MockSubtensor": removed("Use an isolated local test setup or an explicit test double."),
    "Metagraph": removed("Fetch the graph through the Subtensor client."),
    "Config": removed("Use application-owned argument parsing.", "configuration"),
    "logging": removed("Use Python's standard logging for the bittensor namespace.", "configuration"),
}
GRAPH_FIELDS = {
    "S": review("Replace the stake vector with per-neuron total_stake values; review Balance units."),
    "I": review("Use each neuron's incentive field."),
    "D": review("Use each neuron's dividends field."),
    "C": review("Use each neuron's consensus field."),
    "W": review("Use a separate documented weights query; validate its normalized map shape."),
    "B": review("Use a separate documented bonds query; validate its normalized map shape."),
    "axons": review("Each neuron has an axon value; validate the endpoint representation."),
    "sync": review("Refetch a graph at the intended block; the old mutating sync API is not retained."),
    "save": review("Persist a selected normalized record or raw graph explicitly."),
    "load": review("Restore from your own validated snapshot format."),
}
MUTATIONS = frozenset({
    "transfer", "add_stake", "unstake", "unstake_all", "add_stake_multiple",
    "unstake_multiple", "move_stake", "swap_stake", "transfer_stake",
    "set_auto_stake", "lock_stake", "move_lock", "set_perpetual_lock",
    "burned_register", "register", "register_subnet", "root_register",
    "start_call", "serve_axon", "set_weights", "commit_weights", "reveal_weights",
    "set_delegate_take", "set_children", "set_subnet_identity", "claim_root",
    "set_root_claim_type", "add_proxy", "remove_proxy", "remove_proxies",
    "create_pure_proxy", "kill_pure_proxy", "proxy", "announce_coldkey_swap",
    "swap_coldkey_announced", "dispute_coldkey_swap", "clear_coldkey_swap_announcement",
    "set_commitment", "add_liquidity", "modify_liquidity", "remove_liquidity",
    "mev_submit_encrypted", "compose_call", "sign_and_send_extrinsic",
})
MUTATION_RULE = Rule("critical", "state_change", "Legacy state-changing call. Review the official migration guide and requirements manually. No transaction or rewrite is generated.", "transactions")
PIN_RULE = Rule("high", "dependency", "This version constraint targets the old SDK. Plan and test a v11 upgrade deliberately.", "packages-and-install")
PACKAGE_RULE = Rule("high", "dependency", "This standalone legacy package is superseded by the unified SDK. Review dependency migration before changing the environment.", "packages-and-install")
