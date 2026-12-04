# Architecture

```mermaid
flowchart LR
    subgraph Inputs
        SIM["data/simulated/*.csv<br/>6 record types · SIMULATED"]
        GATE["Observatory<br/>outputs/quality_gate.json<br/>(real run)"]
        LLM["Observatory<br/>outputs/events/llm.jsonl<br/>(Claude API cost)"]
    end
    subgraph Python["Python reference (deliveryguard/)"]
        VAL["schema.py<br/>validate"]
        EVI["gate.py<br/>classify evidence:<br/>passed · failed · pending · missing · stale"]
        IND["indicators.py<br/>4 indicators, launch,<br/>exceptions"]
        EVT["events.py<br/>JSONL per record type"]
    end
    subgraph Splunk["Splunk (local trial)"]
        IDX["index deliveryguard"]
        SPL["splunk/searches.spl<br/>must match status.json"]
        DASH["Dashboard Studio:<br/>overview · exceptions ·<br/>Model Evaluation drill-down"]
    end
    SIM --> VAL --> EVI
    GATE --> EVI
    EVI --> IND
    LLM --> IND
    IND --> OUT["outputs/status.json<br/>outputs/exceptions.json"]
    IND --> EVT --> IDX --> SPL --> DASH
    DASH --> SP(["Sponsor decision"])
```

## Gate file contract with Observatory

`outputs/quality_gate.json`, one object, schema in [quality_gate.schema.json](quality_gate.schema.json):

| Field | Type | Meaning |
| --- | --- | --- |
| `run_id` | string | MLflow run of the chosen candidate |
| `metric` | string | e.g. `val_recall` |
| `threshold` | number | agreed minimum |
| `value` | number | measured value |
| `passed` | boolean | must equal `value >= threshold`, or the file is refused |
| `decided_at` | ISO date string | when the gate was decided; older than 14 days at status time = stale |

Extra fields are ignored, so Observatory can add more (for example `precision` or `test_recall`) without breaking DeliveryGuard.
