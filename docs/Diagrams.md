# Architecture and process diagrams

Render these with a Mermaid-enabled Markdown viewer. The ER view expands embedded JSON into logical components. Only ANALYSES is a physical SQL table.

## 1. System architecture

```mermaid
flowchart TB
  UI["React, WaveSurfer and Recharts"] --> API[FastAPI on loopback]
  API --> Media[FFprobe and FFmpeg]
  Media --> Gate[VAD and signal checks]
  Gate --> ML[Cached CPU detector]
  Gate --> Plots[Mel, pitch, spectrum and energy]
  ML --> Merge[Aggregate and explain]
  Plots --> Report[ReportLab PDF]
  Merge --> Report
  Merge --> Store[(SQLite metadata)]
  Store --> API
  Train[Training scripts] --> Weights[Local checkpoints]
  Weights --> ML
  Train --> Evaluation[Evaluation JSON]
  Evaluation --> API
```

## 2. Data flow level 0

```mermaid
flowchart LR
  Person[Reviewer] -->|Recording and preferences| System((VoxGuard AI))
  System -->|Scores, plots and PDF| Person
  Researcher -->|Authorized labeled data| System
  System -->|Measured evaluation results| Researcher
```

## 3. Data flow level 1

```mermaid
flowchart LR
  U[Reviewer] -->|Audio| A((1. Capture))
  A --> B((2. Validate and decode))
  B -->|Samples| C((3. Inspect speech))
  C -->|Evidence| D((4. Present result))
  D --> U
  D -->|Optional metadata| DB[(History)]
  DB --> D
  M[(Model files)] --> C
  R[Researcher] --> E((5. Run experiments))
  E --> M
  E -->|Metrics| D
```

## 4. Data flow level 2 for speech inspection

```mermaid
flowchart TB
  S[Mono samples] --> V((3.1 Detect speech))
  S --> G((3.2 Plot signals))
  V -->|Frame mask| W((3.3 Select overlapping windows))
  W --> P((3.4 Run classifier))
  M[(Weights)] --> P
  P --> A((3.5 Average scores))
  P --> O((3.6 Mute quarters and rescore))
  A --> R[Result object]
  O --> R
  G --> R
  V -->|Quality issues| R
```

## 5. Use cases

```mermaid
flowchart LR
  U[Reviewer] --> A([Upload or record])
  U --> B([Compare and listen])
  U --> C([Export PDF or CSV])
  U --> D([Search and delete history])
  U --> E([Manage privacy])
  A --> F([Inspect uncertain intervals])
  B --> F
  R[Researcher] --> G([Audit source lineage])
  R --> H([Train and validate])
  R --> I([Evaluate held-out data])
  U --> J([Read performance])
  I --> J
```

## 6. Analysis sequence

```mermaid
sequenceDiagram
  actor User
  participant Browser
  participant API
  participant DSP
  participant Model
  participant DB
  User->>Browser: Select a recording
  Browser->>API: POST audio and preferences
  API->>DSP: Validate and decode temporary input
  DSP-->>API: Samples, frame mask and plots
  alt Insufficient speech
    API-->>Browser: Quality result without score
  else Eligible recording
    loop Each eligible window
      API->>Model: Normalized speech
      Model-->>API: Synthetic score
    end
    opt Explanation enabled
      API->>Model: Four masked variants
      Model-->>API: Score changes
    end
    opt Retention enabled
      API->>DB: Commit derived results
    end
    API-->>Browser: File decision and segment estimates
  end
  Browser-->>User: Review or download report
```

## 7. Activity

```mermaid
flowchart TD
  A([Start]) --> B[Choose input]
  B --> C{Valid type and bounds?}
  C -->|No| B
  C -->|Yes| D[Decode, release temporary file]
  D --> E{Speech sufficient?}
  E -->|No| F[Quality warning]
  E -->|Yes| G{Classifier available?}
  G -->|No| H[Unscored inspection]
  G -->|Yes| I[Score intervals]
  I --> J{Inside abstention band?}
  J -->|Yes| K[Uncertain]
  J -->|No| L[Likely human or synthetic]
  F --> M[Review and optional export]
  H --> M
  K --> M
  L --> M
  M --> N([End])
```

## 8. Entity relationship and embedded fields

```mermaid
erDiagram
  ANALYSES {
    string id PK
    string created
    json summary
    json detail
  }
  ANALYSES ||--|| SUMMARY : embeds
  ANALYSES ||--|| DETAIL : embeds
  SUMMARY {
    string filename
    float duration
    float elapsed
    string prediction
    float score
    json model
  }
  DETAIL {
    json quality
    json visual
    json sensitivity
    json segments
  }
  DETAIL ||--o{ SEGMENT : contains
  SEGMENT {
    float start
    float end
    float score
    string prediction
  }
```

## 9. ML pipeline

```mermaid
flowchart TB
  A[Licensed data and labels] --> B[Verify protocol, identity, source and duplicates]
  B --> C[Freeze partitions]
  C --> T[Training]
  C --> V[Validation]
  C --> X[Sealed test]
  T --> F[149 features and baselines]
  T --> N[Log-Mel CNN]
  T --> W[Optional encoder fine-tuning]
  F --> S[Save fitted models]
  N --> S
  W --> S
  S --> K[Calibration, weighting and thresholds]
  V --> K
  K --> L[Lock selection]
  X --> E[Measure held-out error and coverage]
  L --> E
  D[Independent corpus] --> E
  E --> R[Metrics, curves and interpretation]
```
