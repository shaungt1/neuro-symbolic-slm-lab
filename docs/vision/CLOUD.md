# Heavy work in the cloud

When training does not fit on this computer, the lab can rent one for a single run. It is off until you switch it on in **Settings, Cloud**.

**State:** built and tested with a stand-in for AWS on this computer. It has **never run in a real AWS account**. The first real run is a trial. Start it with a small model and one hour.

## Do you need it?

| Work | Where |
|---|---|
| Chat, tests, question lists, pruning, compressing, small models | Here |
| QLoRA on E4B | Here. It used 8.6 GB of the 12 GB card |
| LoRA without compression, full training, distillation with a large teacher | In the cloud, if it does not fit here |

Reckoned from the size of the numbers, not measured. Training needs some gigabytes more than this, depending on how long the examples are:

| Parameters | LoRA, 2 bytes each | Full training, 8 bytes each |
|---|---|---|
| 2 billion | 4 GB | 16 GB |
| 4 billion | 8 GB | 32 GB |
| 8 billion | 16 GB | 64 GB |
| 12 billion | 24 GB | 96 GB |

Full training needs four times as much, because each number also needs its gradient and two notes of the optimizer.

## Recommendation: Amazon SageMaker training jobs

| Reason | Meaning for you |
|---|---|
| A job ends by itself | No forgotten computer that costs money all night. AWS enforces the time limit |
| The highest price is known first | Hours allowed × public price. The lab refuses a run above your limit |
| Spare computers cost less | AWS says up to 90% less than the normal price. A run may wait or be interrupted |
| Savepoints fit | AWS copies them to storage while the run works, and back when it goes on |

### Computers to choose from

Each has one graphics card, because the lab trains on one. Price for one hour in us-east-1, from the [public AWS price list](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonSageMaker/current/us-east-1/index.csv) on 29 December 2026. The lab reads the current price itself.

| Computer | Card | Memory | Price for one hour |
|---|---|---|---|
| ml.g5.2xlarge | NVIDIA A10G | 24 GB | $1.52 |
| ml.g6e.2xlarge | NVIDIA L40S | 48 GB | $2.80 |
| ml.g7e.2xlarge | NVIDIA RTX PRO 6000 | 96 GB | $4.20 |

Begin with the 48 GB card. AWS adds storage, data transfer and tax. These are not part of the price the lab shows.

## Set it up once

1. **Install the [AWS command line](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) and sign in** with `aws login`. The lab uses this sign-in. It never sees or stores a key.
2. **Create the storage and the role.** Read [setup.yaml](../../lab/aws/setup.yaml) first. It creates private storage that empties itself after 30 days, a role that reaches only that storage, and a policy for your user. It starts no computer.

   ```bash
   aws cloudformation deploy --stack-name neuroslm-lab \
     --template-file lab/aws/setup.yaml --capabilities CAPABILITY_IAM --region us-east-1
   ```

3. **Switch it on** in Settings, Cloud. Choose the region, the computer, the hours and your limit in dollars.
4. **Press Check the connection.** New accounts often may use none of these computers. The check names the exact limit to ask for in Service Quotas. `./start.sh cloud check` does the same in a terminal.

If your user is not an administrator, attach the policy named `UserPolicy` in the outputs of the setup.

## A run

```mermaid
sequenceDiagram
  participant You
  participant Lab
  participant Store as Your AWS storage
  participant Box as Rented computer
  You->>Lab: Run in the cloud
  Lab->>You: Highest price, and what is sent
  You->>Lab: Agree
  Lab->>Store: Code, chosen data, changed models
  Lab->>Box: Order, with a time limit
  Box->>Store: Savepoints while it trains
  Box-->>Lab: Log and progress
  Box->>Store: Result, then it is gone
  Lab->>Store: Collect the result
```

The result appears in the experiment as if it had been made here. All training pipelines can do this: LoRA, QLoRA, DoRA, full, distillation and DPO.

| Sent | Not sent |
|---|---|
| The lab's code and library cards | Your inbox |
| The data file you chose | Other data, documents, tests and chats |
| Name, question, description and settings of the experiment | Its notes, conclusion and capabilities |
| Models and adapters you changed | Untouched originals from Hugging Face. AWS gets the same version there itself |

An experiment marked **local only** is refused.

## When something goes wrong

| What | What happens |
|---|---|
| You press **Stop** | The rented computer is stopped first. If AWS does not confirm, the lab says so and keeps watching |
| The lab is closed, or the internet is gone | The run goes on and ends by itself. **Start again** finds it and collects the result, without paying twice |
| The time runs out | The run stops. **Start again** goes on from the last savepoint, as a new paid run |
| AWS takes a spare computer back | AWS waits for another one and goes on from the last savepoint |
| The price rose, or you changed the settings, after you agreed | The run is refused if it could cost more than you agreed to |

The Hugging Face originals used here must be open to everyone. A model that needs a sign-in cannot be fetched by the rented computer yet.

## Undo everything

Switch it off in Settings. To remove the setup, run `aws cloudformation delete-stack --stack-name neuroslm-lab`. The storage stays, so that no result is lost. Delete it in the S3 console.

## Why not Azure first?

Azure Machine Learning can do the same with a compute cluster that shrinks to zero computers. It is **not connected**. Two things made AWS the better first choice:

- The highest price of a run is easier to guarantee. With Azure's spot computers the price varies, and its documentation says that a maximum price cannot be set.
- An Azure cluster has to be set up and set to shrink. An AWS training job always ends.

If you already pay for Azure, it is worth connecting. Only [cloud.py](../../lab/cloud.py) and [aws/](../../lab/aws/) would need a sibling.

## Sources

- AWS: [spot training](https://docs.aws.amazon.com/sagemaker/latest/dg/model-managed-spot-training.html), [time limit](https://docs.aws.amazon.com/sagemaker/latest/APIReference/API_StoppingCondition.html), [savepoints](https://docs.aws.amazon.com/sagemaker/latest/dg/model-checkpoints.html), [quotas](https://docs.aws.amazon.com/sagemaker/latest/dg/train-get-capacity.html), [roles](https://docs.aws.amazon.com/sagemaker/latest/dg/sagemaker-roles.html), [images](https://aws.github.io/deep-learning-containers/reference/available_images/)
- Azure: [low-priority and spot computers](https://learn.microsoft.com/en-us/azure/machine-learning/how-to-use-low-priority-batch?view=azureml-api-2), [compute clusters](https://learn.microsoft.com/en-us/azure/machine-learning/how-to-create-attach-compute-cluster?view=azureml-api-2)
