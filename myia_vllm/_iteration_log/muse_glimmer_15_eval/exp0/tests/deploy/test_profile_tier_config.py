# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the vLLM project
"""Deployment contract: the tier configuration of the production profile must
still build through upstream's factory.

Re-scaffold of ``overlay_nightly_3d7020db_fsadmit/tests/
test_profile_tier_config.py`` to the base of ``vllm-openai-muse15-test:v1``
(upstream ``44d15cc43``, vLLM ``0.35.0rc1.dev928``). The two tests and their
intent are unchanged. ``[exp0]`` changes: the profile is a copy of
``myia_vllm/configs/docker/profiles/medium-swift15-27b-fstier.yml`` (the
rollback profile that runs the fs tier) read from this exp0 directory, and
the out-of-tree tier module from exp0/lru_fs_tier -- the container mounts
only ``D:/vllm/.tmp/muse_eval_20261220`` at ``/work``. Both paths can be
overridden with ``EXP0_PROFILE`` / ``EXP0_TIER_MODULE_DIR``.

Prod hands the fs tier to vLLM as a JSON blob inside ``--kv-transfer-config``
(``medium-swift15-27b-fstier.yml``). Upstream resolves it in
``SecondaryTierFactory``: ``type`` is looked up in the registry and, when it
is not a registered name, imported from ``module_path``; both keys are then
dropped and every remaining key is passed as a keyword to the tier class. A
renamed or removed parameter therefore fails at engine **boot**, not at test
time -- which is what this file is for.
"""

import inspect
import json
import os
import re
import sys
from pathlib import Path

# [exp0] paths inside the throwaway container (was /profiles and /opt/kv_tier)
PROFILE = Path(
    os.environ.get(
        "EXP0_PROFILE",
        "/work/exp0/tests/deploy/profiles/medium-swift15-27b-fstier.yml",
    )
)
TIER_MODULE_DIR = os.environ.get("EXP0_TIER_MODULE_DIR", "/work/exp0/lru_fs_tier")


def _fs_tier_config() -> dict:
    text = PROFILE.read_text(encoding="utf-8")
    match = re.search(r"--kv-transfer-config\s+'(\{.*?\})'", text)
    assert match, "no --kv-transfer-config in the production profile"
    extra = json.loads(match.group(1))["kv_connector_extra_config"]
    (tier_config,) = extra["secondary_tiers"]
    return tier_config


def test_profile_tier_resolves_to_our_out_of_tree_class():
    sys.path.insert(0, TIER_MODULE_DIR)
    from vllm.v1.kv_offload.tiering.base import SecondaryTierManager
    from vllm.v1.kv_offload.tiering.factory import SecondaryTierFactory

    tier_cls = SecondaryTierFactory.get_tier_class(_fs_tier_config())
    assert tier_cls.__name__ == "TouchOnHitFsTier"
    assert issubclass(tier_cls, SecondaryTierManager)


def test_profile_keys_name_parameters_upstream_still_has():
    """What the factory forwards, once its two routing keys are dropped, must
    name a parameter of the base class our tier forwards to."""
    sys.path.insert(0, TIER_MODULE_DIR)
    import lru_fs_tier

    forwarded = set(_fs_tier_config()) - {"type", "module_path"}
    params = inspect.signature(lru_fs_tier.FileSystemTierManager.__init__).parameters
    unknown = forwarded - set(params)
    assert not unknown, f"upstream no longer accepts {sorted(unknown)}"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])