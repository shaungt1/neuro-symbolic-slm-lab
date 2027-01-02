"""Rent a computer for one training run, when the graphics card here is too small. Off until you switch it on.

A run is an Amazon SageMaker training job: AWS starts a computer, does the work, stores the result and takes the
computer away again. It cannot run longer than the hours you allowed, so the highest price is known before it starts.

- Nothing leaves this computer before you have seen the highest price and agreed to it.
- The lab never sees or stores an AWS key. It uses the sign-in of the AWS tools on this computer.
- Only what the run needs is sent: the lab's code, the chosen data, and changed models. AWS gets original models
  from Hugging Face itself, in the same version. Experiments marked local only are refused.

python -m lab.cloud run --job=ID    what the queue starts: send, watch, bring back
python -m lab.cloud inside          what the rented computer starts
"""

import argparse
import csv
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
import uuid
from datetime import date
from pathlib import Path

from . import folders, pipelines, store
from .models import CATALOG, locate, manifest, registry
from .paths import ROOT, STATE

HOME = STATE / "cloud"
STACK = "neuroslm-lab"  # What lab/aws/setup.yaml creates.
IMAGE = "763104351884.dkr.ecr.{region}.amazonaws.com/pytorch-training:2.10.0-gpu-py313-cu130-ubuntu22.04-sagemaker"
PIPELINES = ("lora", "qlora", "dora", "full", "distill", "dpo")
PRICES = "https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonSageMaker/current/{region}/index.csv"
# One graphics card each, because the lab trains on one.
COMPUTERS = {
    "ml.g5.2xlarge": dict(card="NVIDIA A10G", memory=24),
    "ml.g6e.2xlarge": dict(card="NVIDIA L40S", memory=48),
    "ml.g7e.2xlarge": dict(card="NVIDIA RTX PRO 6000", memory=96),
}  # fmt: skip
# Where AWS listed a price for at least one of them on 2026-12-29.
REGIONS = ("us-east-1", "us-east-2", "us-west-2", "ca-central-1", "sa-east-1", "eu-central-1", "eu-north-1", "eu-south-2",
           "eu-west-1", "eu-west-2", "eu-west-3", "ap-east-1", "ap-northeast-1", "ap-northeast-2", "ap-northeast-3",
           "ap-south-1", "ap-south-2", "ap-southeast-2", "ap-southeast-3", "ap-southeast-5", "il-central-1", "me-central-1")  # fmt: skip
NORMAL = dict(on=False, region="us-east-1", computer="ml.g6e.2xlarge", hours=4, spot=True, most=20)
begun = {}  # In the process of one run: the settings it started with. A change on the page counts for the next run.


# Settings


def settings():
    if begun:
        return dict(begun)
    try:
        saved = json.loads((HOME / "settings.json").read_bytes())
    except (OSError, ValueError):
        saved = {}
    return NORMAL | {k: v for k, v in saved.items() if k in NORMAL}


def change(new):
    now = settings() | {k: v for k, v in new.items() if v is not None}
    if now["region"] not in REGIONS or now["computer"] not in COMPUTERS:
        raise ValueError("Choose a region and a computer from the list")
    if not 1 <= now["hours"] <= 72:
        raise ValueError("Allow between 1 and 72 hours")
    if not 1 <= now["most"] <= 1000:
        raise ValueError("The highest price for one run must be from 1 to 1000 dollars")
    HOME.mkdir(parents=True, exist_ok=True)
    store.write(HOME / "settings.json", json.dumps(now, indent=2))
    return overview()


def overview():
    """For the settings page. Prices are only looked up when the cloud is switched on."""
    now, price, problem = settings(), {}, None
    if now["on"]:
        try:
            price = prices(now["region"])
        except ValueError as e:
            problem = str(e)
    return dict(now, regions=REGIONS, pipelines=PIPELINES, problem=problem, stack=STACK,
                computers=[dict(id=k, price=price.get(k), **v) for k, v in COMPUTERS.items()])  # fmt: skip


def prices(region):
    """Dollars for one hour, from the price list AWS publishes for everybody. Looked up once a day."""
    file, today = HOME / f"prices-{region}.json", date.today().isoformat()
    try:
        known = json.loads(file.read_bytes())
        if known["day"] == today:
            return known["prices"]
    except (OSError, ValueError, KeyError):
        pass
    try:
        with urllib.request.urlopen(PRICES.format(region=region), timeout=40) as reply:
            rows = list(csv.reader(io.StringIO(reply.read().decode("utf8"))))
        top = next(i for i, r in enumerate(rows) if r and r[0] == "SKU")
        kind, dollars, terms, unit = (rows[top].index(c) for c in ("Instance Type", "PricePerUnit", "TermType", "Unit"))
        found = {c: float(r[dollars]) for r in rows[top + 1 :] for c in COMPUTERS
                 if r[kind] == f"{c}-Training" and r[terms] == "OnDemand" and r[unit] == "Hrs"}  # fmt: skip
    except (OSError, ValueError, IndexError, StopIteration) as e:
        raise ValueError(f"The price list of AWS could not be read ({str(e)[:100]}). Without a price nothing starts") from e
    HOME.mkdir(parents=True, exist_ok=True)
    store.write(file, json.dumps(dict(day=today, prices=found)))
    return found


def aws(name, region=None):
    try:
        import boto3
        from botocore.config import Config
    except ImportError:
        raise ValueError("The AWS package is missing. Run ./start.sh setup") from None
    return boto3.client(name, region_name=region or settings()["region"],
                        config=Config(connect_timeout=15, read_timeout=60, retries=dict(mode="standard", total_max_attempts=6)))  # fmt: skip


def explain(error):
    """An AWS error in words a person can act on."""
    code = getattr(error, "response", {}).get("Error", {}).get("Code", "")
    text = getattr(error, "response", {}).get("Error", {}).get("Message", "") or str(error)
    kind = type(error).__name__
    if kind in ("NoCredentialsError", "TokenRetrievalError", "UnauthorizedSSOTokenError", "SSOTokenLoadError", "LoginRefreshRequired",
                "CredentialRetrievalError") or code in ("ExpiredToken", "ExpiredTokenException", "InvalidClientTokenId"):  # fmt: skip
        return "You are not signed in to AWS on this computer, or the sign-in ran out. Run: aws login"
    if code in ("AccessDenied", "AccessDeniedException", "UnauthorizedOperation"):
        return f"Your AWS user may not do this. {text[:300]}"
    if code == "ResourceLimitExceeded":
        return ("AWS has not given your account any of these computers yet. Ask for more under Service Quotas, SageMaker, "
                f"then try again. {text[:200]}")  # fmt: skip
    return f"AWS said: {text[:400]}"


def failures():
    from boto3.exceptions import Boto3Error
    from botocore.exceptions import BotoCoreError, ClientError

    return BotoCoreError, ClientError, Boto3Error


def place(region=None):
    """The storage and the role that lab/aws/setup.yaml made."""
    found = aws("cloudformation", region).describe_stacks(StackName=STACK)["Stacks"][0]
    out = {o["OutputKey"]: o["OutputValue"] for o in found.get("Outputs", [])}
    if not {"Bucket", "Role"} <= out.keys():
        raise ValueError(f"The setup {STACK} is not finished in this region")
    return out["Bucket"], out["Role"]


def check():
    """Can a run start? Asks AWS four questions, changes nothing and costs nothing."""
    now, steps = settings(), []
    aws("sts")  # Says so when the package is missing.
    bad = failures()

    def step(name, work):
        try:
            steps.append(dict(name=name, ok=True, text=work()))
        except (*bad, ValueError, KeyError, IndexError) as e:
            steps.append(dict(name=name, ok=False, text=str(e) if isinstance(e, ValueError) else explain(e)))
        return steps[-1]["ok"]

    def quota():
        want = f"{now['computer']} for {'spot ' if now['spot'] else ''}training job usage"
        for page in aws("service-quotas").get_paginator("list_service_quotas").paginate(ServiceCode="sagemaker"):
            for q in page["Quotas"]:
                if q["QuotaName"] == want:
                    if q["Value"] < 1:
                        raise ValueError(f"Your account may use 0 of them. In the AWS console, open Service Quotas, SageMaker, "
                                         f"search for “{want}” and ask for 1")  # fmt: skip
                    return f"Your account may use {q['Value']:g} at once"
        raise ValueError(f"AWS does not list “{want}” in this region. Choose another computer or region")

    def price():
        found = prices(now["region"]).get(now["computer"])
        if not found:
            raise ValueError("AWS lists no price for this computer in this region. Choose another one")
        return f"${found:.2f} for each hour"

    step("Price", price)
    if step("Sign-in", lambda: "Signed in to the account ending in " + aws("sts").get_caller_identity()["Account"][-4:]):
        step("Storage and role", lambda: "Uses " + place()[0])
        step("Allowed number", quota)
    return dict(ready=all(s["ok"] for s in steps) and len(steps) == 4, steps=steps)


# What one run needs


def used(pipeline, values, experiment):
    """The models, adapters and data files a form names."""
    kinds = {f["name"]: f["kind"] for f in pipelines.BY_ID[pipeline]["fields"]}
    pick = lambda kind: sorted({str(v) for k, v in values.items() if v and kinds.get(k) == kind})  # noqa: E731
    about = store.load(experiment)
    return about, pick("model"), pick("adapter"), [about.resource(d) for d in pick("data")]


def source(model):
    """Where an untouched original came from, so that AWS can get the same files itself. None for everything else."""
    folder = locate(model)
    if manifest(folder):
        return None
    if (folder / "source.json").is_file():
        origin = json.loads((folder / "source.json").read_bytes())
        return dict(repo=origin["repo"], revision=origin["revision"], files={f["name"]: f.get("sha256") for f in origin["files"]})
    known = next((v for k, v in CATALOG.items() if k == model), None)
    if known and (folder / "revision.txt").is_file() and (folder / "revision.txt").read_text("utf8").strip() == known[1]:
        from .download import FILES

        return dict(repo=known[0], revision=known[1], files={f: known[3] if f == FILES[-1] else None for f in FILES})
    return None


def files(folder):
    return [(p.relative_to(folder).as_posix(), p) for p in sorted(folder.rglob("*")) if p.is_file()]


def weigh(folder):
    return sum(p.stat().st_size for _, p in files(folder))


def plan(pipeline, values, experiment):
    """What a run would send, use and cost at most. Changes nothing."""
    now = settings()
    if not now["on"]:
        raise ValueError("The cloud is switched off. Switch it on in Settings, Cloud")
    if pipeline not in PIPELINES:
        raise ValueError("Only training can run in the cloud. Everything else is quick enough here")
    pipelines.command(pipeline, values, experiment)
    about, models, adapters, data = used(pipeline, values, experiment)
    if about.local_only:
        raise ValueError(f"{about.id} is marked to stay on this computer, so nothing of it is sent to a cloud")
    price = prices(now["region"]).get(now["computer"])
    if not price:
        raise ValueError("AWS lists no price for this computer in this region. Choose another one in Settings, Cloud")
    names = {m["id"]: m["name"] for m in registry()}
    sends, fetches = [dict(name="The lab's code and the plan of the experiment", bytes=None)], []
    sends += [dict(name=r.name, bytes=store.locate(about, r).stat().st_size) for r in data]
    sends += [dict(name=a, bytes=weigh(locate(a, "adapters"))) for a in adapters]
    for m in models:
        if source(m):
            fetches.append(names.get(m, m))
        else:
            sends.append(dict(name=names.get(m, m), bytes=weigh(locate(m))))
    most = round(price * now["hours"], 2)
    if most > now["most"]:
        raise ValueError(f"This could cost ${most:.2f}. Your limit for one run is ${now['most']:.2f}. Allow fewer hours, choose "
                         "a smaller computer or raise the limit in Settings, Cloud")  # fmt: skip
    return dict(computer=now["computer"], **COMPUTERS[now["computer"]], region=now["region"], hours=now["hours"], spot=now["spot"],
                price=price, most=most, sends=sends, fetches=fetches)  # fmt: skip


def allow(item, experiment):
    """Called before a run is queued. `agreed` is the highest price the person saw and accepted."""
    most = plan(item["pipeline"], item["values"], experiment)["most"]
    if most > item["cloud"] + 0.005:
        raise ValueError(f"The highest price is now ${most:.2f}, and you agreed to ${item['cloud']:.2f}. Look at it again")


def code():
    """The parts of the lab a training run needs."""
    skip = {"__pycache__", "aws"}
    out = [(f"lab/{name}", p) for name, p in files(ROOT / "lab") if not skip & set(Path(name).parts)]
    out += [(f"library/{name}", p) for name, p in files(ROOT / "library") if not name.startswith("inbox/")]
    return out + [(n, ROOT / n) for n in ("pyproject.toml", "uv.lock", "README.md")]


def pack(pipeline, values, experiment, target):
    """Write lab.tar.gz. Only the chosen files of the experiment go in.

    Returns a fingerprint of the settings and the data. The lab's own code is not part of it, so that an update of the
    lab still finds a run that was already paid.
    """
    about, models, adapters, data = used(pipeline, values, experiment)
    home = store.folder(experiment)
    slim = about.model_copy(update=dict(resources=data, capabilities=[], notes="", conclusion=""))
    text = store.yaml.safe_dump(slim.model_dump(mode="json"), sort_keys=False, allow_unicode=True).encode()
    entries = [(f"experiments/{home.name}/{r.path}", store.locate(about, r)) for r in data]
    for a in adapters:
        entries += [(f"experiments/{home.name}/adapters/{a}/{n}", p) for n, p in files(locate(a, "adapters"))]
    mark = hashlib.sha256(json.dumps([pipeline, values, experiment, models], sort_keys=True).encode())
    with tarfile.open(target, "w:gz") as out:
        for name, path in entries:
            out.add(path, name, recursive=False)
            mark.update(name.encode() + store.digest(path).encode())
        for name, path in code():
            out.add(path, name, recursive=False)
        info = tarfile.TarInfo(f"experiments/{home.name}/experiment.yaml")
        info.size = len(text)
        out.addfile(info, io.BytesIO(text))
    return mark.hexdigest()


# On this computer: send, watch, bring back


def stored(s3, bucket, key):
    """The size of a file in the storage, or None."""
    try:
        return s3.head_object(Bucket=bucket, Key=key)["ContentLength"]
    except failures()[1] as e:
        if e.response["Error"]["Code"] not in ("404", "NoSuchKey", "NotFound"):
            raise
        return None


def upload(s3, bucket, key, path):
    """Send a file unless the same one is there from an earlier run."""
    size = path.stat().st_size
    if stored(s3, bucket, key) == size:
        return
    print(f"Sending {path.name}, {size / 1e6:,.0f} MB", flush=True)
    s3.upload_file(str(path), bucket, key)


def describe(sagemaker, name):
    try:
        return sagemaker.describe_training_job(TrainingJobName=name)
    except failures()[1] as e:
        if "not found" in e.response["Error"]["Message"].lower():
            return None
        raise


def request(name, bucket, role, now, channels):
    """The order AWS gets. MaxRuntimeInSeconds is what limits the price."""
    seconds = int(now["hours"] * 3600)
    limit = dict(MaxRuntimeInSeconds=seconds)
    # Every try of the same run shares its savepoints, so a run that was cut off goes on where it was.
    if now["spot"]:
        limit["MaxWaitTimeInSeconds"] = seconds + 6 * 3600  # Waiting for a free computer is not paid.
    return dict(
        TrainingJobName=name,
        AlgorithmSpecification=dict(TrainingImage=IMAGE.format(region=now["region"]), TrainingInputMode="File",
                                    ContainerEntrypoint=["bash", "/opt/ml/input/data/lab/run.sh"]),
        RoleArn=role,
        InputDataConfig=[dict(ChannelName=c, DataSource=dict(S3DataSource=dict(
            S3DataType="S3Prefix", S3Uri=f"s3://{bucket}/{prefix}/", S3DataDistributionType="FullyReplicated")))
            for c, prefix in channels.items()],
        OutputDataConfig=dict(S3OutputPath=f"s3://{bucket}/results"),
        CheckpointConfig=dict(S3Uri=f"s3://{bucket}/savepoints/{name.rsplit('-', 1)[0]}", LocalPath="/opt/ml/checkpoints"),
        ResourceConfig=dict(InstanceType=now["computer"], InstanceCount=1, VolumeSizeInGB=200),
        StoppingCondition=limit,
        EnableManagedSpotTraining=now["spot"],
        Tags=[dict(Key="made-by", Value=STACK)],
    )  # fmt: skip


def send(job, sagemaker):
    """Start the run, or find the one an earlier try has already started. Returns its name."""
    now, (bucket, role), s3 = settings(), place(), aws("s3")
    pipeline, values, experiment = job["pipeline"], job["values"], job["experiment"]
    models = used(pipeline, values, experiment)[1]
    with tempfile.TemporaryDirectory(dir=HOME) as temp:
        archive = Path(temp) / "lab.tar.gz"
        mark = pack(pipeline, values, experiment, archive)[:12]
        for n in range(1, 50):
            name = f"neuroslm-{experiment.lower()}-{mark}-{n}"
            found = describe(sagemaker, name)
            state = found and found["TrainingJobStatus"]
            # A finished run whose result was tidied away after 30 days is of no use any more.
            if state in ("InProgress", "Stopping") or state == "Completed" and stored(s3, *artifact(found)) is not None:
                print(f"Found this run in the cloud already: {name}", flush=True)
                return name
            if not found:
                break
        allow(job, experiment)  # Switched off, marked local only or more expensive while it waited?
        channels, get = dict(lab=f"runs/{name}"), {}
        for i, m in enumerate(models):
            if origin := source(m):
                get[m] = origin
                continue
            parts = files(locate(m))
            print(f"Comparing {m} with what was sent before", flush=True)
            same = hashlib.sha256("".join(n + store.digest(p) for n, p in parts).encode()).hexdigest()[:16]
            for part, path in parts:
                upload(s3, bucket, f"models/{m}-{same}/{part}", path)
            channels[f"m{i}"], get[m] = f"models/{m}-{same}", dict(channel=f"m{i}")
        (Path(temp) / "request.json").write_text(json.dumps(
            dict(pipeline=pipeline, values=values, experiment=experiment, folder=store.folder(experiment).name, models=get)), "utf8")  # fmt: skip
        # Always with plain line ends, whatever Git did on Windows.
        (Path(temp) / "run.sh").write_bytes((ROOT / "lab/aws/run.sh").read_bytes().replace(b"\r\n", b"\n"))
        for part in ("request.json", "run.sh", "lab.tar.gz"):
            upload(s3, bucket, f"runs/{name}/{part}", Path(temp) / part)
    remember(job["id"], name)  # First, so that Stop finds it whatever happens next.
    sagemaker.create_training_job(**request(name, bucket, role, now, channels))
    print(f"Started {name} on {now['computer']} in {now['region']}. It ends by itself after {now['hours']} hours at the latest", flush=True)
    return name


def artifact(found):
    return found["ModelArtifacts"]["S3ModelArtifacts"].removeprefix("s3://").split("/", 1)


def remember(job_id, name):
    HOME.mkdir(parents=True, exist_ok=True)
    store.write(HOME / f"{job_id}.json", json.dumps(dict(name=name, region=settings()["region"])))


def follow(logs, name, seen):
    """Print what the rented computer wrote since the last look."""
    group = "/aws/sagemaker/TrainingJobs"
    try:
        streams = logs.describe_log_streams(logGroupName=group, logStreamNamePrefix=name + "/")["logStreams"]
    except failures()[1] as e:
        if e.response["Error"]["Code"] == "ResourceNotFoundException":
            return  # Nothing was written yet.
        raise
    for stream in streams:
        key = stream["logStreamName"]
        while True:
            more = dict(nextToken=seen[key]) if key in seen else {}
            page = logs.get_log_events(logGroupName=group, logStreamName=key, startFromHead=True, **more)
            for event in page["events"]:
                print(event["message"].rstrip(), flush=True)
            if page["nextForwardToken"] == seen.get(key):
                break
            seen[key] = page["nextForwardToken"]


def watch(sagemaker, name, every=15):
    """Wait for the end. A short loss of the internet connection does not matter, the run goes on without us."""
    logs, seen, said, lost = aws("logs"), {}, "", 0
    found = dict(TrainingJobStatus="InProgress", SecondaryStatus="Starting")  # AWS may need a moment to list it.
    while True:
        try:
            found = describe(sagemaker, name) or found
            follow(logs, name, seen)
            lost = 0
        except failures() as e:
            lost += 1
            if lost > 40:
                raise ValueError(f"{explain(e)}. The run goes on in the cloud and ends by itself. Press Start again later to "
                                 "collect the result. It is not paid twice") from e  # fmt: skip
            print("No answer from AWS, trying again:", explain(e), flush=True)
            time.sleep(every)
            continue
        state = found["SecondaryStatus"]
        if state != said:
            print("In the cloud:", re.sub(r"(?<!^)(?=[A-Z])", " ", state).lower(), flush=True)
            said = state
        if found["TrainingJobStatus"] in ("Completed", "Failed", "Stopped"):
            return found
        time.sleep(every)


def bring(found, job):
    """Download the result and put it into the experiment, as if it had been made here."""
    out, home = job["values"]["out"], store.folder(job["experiment"])
    bucket, key = artifact(found)
    s3 = aws("s3")
    size = s3.head_object(Bucket=bucket, Key=key)["ContentLength"]
    if shutil.disk_usage(home).free < 2.5 * size + 5 * 2**30:
        raise ValueError(f"The result needs {2.5 * size / 1e9:.1f} GB of free space. Make room, then press Start again. It waits in the cloud")
    print(f"Bringing the result back, {size / 1e6:,.0f} MB", flush=True)
    with tempfile.TemporaryDirectory(dir=HOME) as temp:
        s3.download_file(bucket, key, str(Path(temp) / "model.tar.gz"))
        with tarfile.open(Path(temp) / "model.tar.gz") as archive:
            archive.extractall(Path(temp) / "out", filter="data")
        kind = next((k for k in ("adapters", "models") if (Path(temp) / "out" / k / out).is_dir()), None)
        if not kind:
            raise ValueError("The run ended without a result")
        target = home / kind / out
        if target.exists():
            raise ValueError(f"{out} already exists")
        # The name says which process writes it, so that a half-finished copy is tidied up at the next start.
        half = target.parent / f".{uuid.uuid4().hex}.{os.getpid()}"
        half.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(Path(temp) / "out" / kind / out), half)
        folders.finish(half, target)
    print("Saved", target, flush=True)


def run(job_id):
    job = json.loads((STATE / "jobs" / f"{job_id}.json").read_bytes())
    HOME.mkdir(parents=True, exist_ok=True)
    begun.update(settings())
    sagemaker = aws("sagemaker")
    try:
        name = send(job, sagemaker)
        remember(job_id, name)
        found = watch(sagemaker, name)
        if paid := found.get("BillableTimeInSeconds"):
            price = prices(settings()["region"]).get(found["ResourceConfig"]["InstanceType"])
            print(f"Paid time: {paid / 60:.0f} minutes" + (f", about ${paid / 3600 * price:.2f}" if price else ""), flush=True)
        if found["TrainingJobStatus"] != "Completed":
            why = found.get("FailureReason") or ("It reached the time you allowed" if "MaxRuntime" in found["SecondaryStatus"]
                                                 else "It was stopped")  # fmt: skip
            raise ValueError(why[:600])
        bring(found, job)
    except failures() as e:
        raise ValueError(explain(e)) from e


def stop(job_id):
    """Stop the rented computer too. Raises when AWS did not confirm it, because it would cost money."""
    try:
        known = json.loads((HOME / f"{job_id}.json").read_bytes())
    except FileNotFoundError:
        return  # Nothing was started yet.
    client = aws("sagemaker", known["region"])
    try:
        found = describe(client, known["name"])
        if not found:
            raise ValueError("The computer in the cloud is being ordered right now. Press Stop again in a few seconds")
        if found["TrainingJobStatus"] == "InProgress":
            client.stop_training_job(TrainingJobName=known["name"])
    except failures() as e:
        raise ValueError(f"The computer in the cloud could not be stopped. {explain(e)} You can also stop {known['name']} in the "
                         "AWS console, SageMaker, Training jobs") from e  # fmt: skip


# On the rented computer


def fetch(model, about, data, home):
    """Put one model where the lab looks for it."""
    from . import paths

    if channel := about.get("channel"):
        target = home / "models" / model
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(data / channel, target)
        return
    from huggingface_hub import snapshot_download

    target = paths.MODELS / model
    print(f"Getting {about['repo']} from Hugging Face", flush=True)
    snapshot_download(about["repo"], revision=about["revision"], allow_patterns=list(about["files"]), local_dir=target)
    shutil.rmtree(target / ".cache", ignore_errors=True)
    for name, sha in about["files"].items():
        if sha and store.digest(target / name) != sha:
            raise ValueError(f"{name} of {about['repo']} is not the same file as on your computer")
    if model in CATALOG:
        (target / "revision.txt").write_text(about["revision"], "utf8")
    else:
        store.write(target / "source.json", json.dumps(dict(
            name=about["repo"].split("/")[1], repo=about["repo"], revision=about["revision"],
            files=[dict(name=n, size=(target / n).stat().st_size, sha256=s) for n, s in about["files"].items()])))  # fmt: skip


def inside():
    ml = Path(os.environ["LAB_CLOUD"])
    data = ml / "input" / "data"
    try:
        ask = json.loads((data / "lab" / "request.json").read_bytes())
        home = Path(os.environ["LAB_EXPERIMENTS"]) / ask["folder"]
        for model, about in ask["models"].items():
            fetch(model, about, data, home)
        _, args = pipelines.command(ask["pipeline"], ask["values"], ask["experiment"])
        if code := subprocess.run(args, cwd=ROOT).returncode:
            raise ValueError(f"Training ended with an error (code {code}). The log says why")
        for kind in ("adapters", "models"):
            made = home / kind / ask["values"]["out"]
            if made.is_dir():
                shutil.copytree(made, ml / "model" / kind / made.name)
    except Exception as e:
        (ml / "output").mkdir(parents=True, exist_ok=True)
        (ml / "output" / "failure").write_text(str(e)[:1000], "utf8")
        raise


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("action", choices=["run", "inside", "check"])
    p.add_argument("--job", default="")
    a = p.parse_args()
    try:
        if a.action == "check":
            for s in check()["steps"]:
                print("ok " if s["ok"] else "no ", s["name"] + ":", s["text"])
        elif a.action == "run":
            run(a.job)
        else:
            inside()
    except ValueError as e:
        sys.exit(f"Stopped: {e}")
