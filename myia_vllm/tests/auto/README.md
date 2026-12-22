# Generated unit tests

The `test_gen_*.py` files of this directory are written by a small local model and
kept by execution: see [`mini_tests`](../../scripts/adoption/mini_tests/README.md).
Each test passes on the code it was written for and detects at least one modified
version of the function.

A test that fails after a change says that the behaviour changed, not that it is wrong.
If the change is wanted, correct or delete the test: the function comes back in the
queue when its tests are gone.
