# HTTP function

Python 3.12 Azure Functions v4 application. `GET /api/hello` returns HTTP 200 and `Hello, FoggyKitchen!`.

The repository-level `azure-pipelines-functions.yml` builds a ZIP, publishes it as a pipeline artifact, verifies its SHA256 digest, deploys with `AzureFunctionApp@2`, and checks HTTP 200. No automatic CI or PR trigger is enabled.

The caller supplies an existing workload-identity-federated Azure service connection and authorizes it for this pipeline. Supply a nonsecret variable group with `functionAppName`, `resourceGroupName`, `keyVaultName`, and `secretName`. A separate Key Vault-linked group must expose `secretVar`; `secretName` names that same vault secret. Default group names and the connection name can be changed through pipeline parameters. Secret values are never stored in this repository.

The final step compares the variable-group secret with a fresh vault read in memory, reports only MATCH/MISMATCH and length, and fails for empty, unresolved or different values. It suppresses vault command output and never prints either secret or its digest. The pipeline identity needs Get/List on that vault. The function itself does not return secret material.

Microsoft-hosted agents need reachable Function App/SCM and vault endpoints. Private endpoints need a separately configured self-hosted agent. Deployment permissions and actual runtime behavior must be validated by the caller; this change has not run a cloud pipeline.

The verification task maps the vault item name to `KV_ITEM_NAME`. Azure Pipelines
reserves environment prefixes such as `secret`; do not use `SECRET_NAME` as an
explicit environment key. The variable-group contract (`secretName`, `secretVar`)
is unchanged; values are mapped explicitly into safe task environment names.

Offline verification: `python3 -m unittest discover -s tests -v` (requires PyYAML).
Tests exercise the actual inline verifier with synthetic values and no Azure calls.
