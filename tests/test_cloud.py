"""The cloud is played by small stand-ins here. No test reaches AWS, and none needs an account."""

import io
import json
import shutil
import tarfile
import threading

import pytest

pytest.importorskip("boto3")
import boto3  # noqa: E402
from botocore.exceptions import ClientError, EndpointConnectionError, NoCredentialsError  # noqa: E402
from botocore.stub import Stubber  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from lab import cloud, jobs, pipelines, store  # noqa: E402
from lab.api import app  # noqa: E402

client = TestClient(app)
ROLE = "arn:aws:iam::123456789012:role/lab"
real_prices = cloud.prices


def no(code="404", text="Not Found"):
    return ClientError(dict(Error=dict(Code=code, Message=text)), "Something")


class Storage:
    """A bucket as a folder."""

    def __init__(self, home):
        self.home, self.sent = home, []

    def head_object(self, Bucket, Key):
        if not (self.home / Key).is_file():
            raise no()
        return dict(ContentLength=(self.home / Key).stat().st_size)

    def upload_file(self, path, bucket, key):
        (self.home / key).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(path, self.home / key)
        self.sent.append(key)

    def download_file(self, bucket, key, path):
        shutil.copy(self.home / key, path)


class Trainer:
    def __init__(self):
        self.runs, self.stopped, self.broken = {}, [], None

    def describe_training_job(self, TrainingJobName):
        if self.broken:
            raise self.broken
        if TrainingJobName not in self.runs:
            raise no("ValidationException", "Requested resource not found.")
        return self.runs[TrainingJobName]

    def create_training_job(self, **ask):
        self.runs[ask["TrainingJobName"]] = dict(TrainingJobStatus="InProgress", SecondaryStatus="Training", ask=ask)

    def stop_training_job(self, TrainingJobName):
        self.stopped.append(TrainingJobName)


class Logs:
    def describe_log_streams(self, **_):
        raise no("ResourceNotFoundException")


@pytest.fixture
def lab(fresh, monkeypatch, tmp_path):
    """An experiment with a small changed model and two data files, and a switched-on cloud that is only played."""
    shutil.rmtree(cloud.HOME, ignore_errors=True)
    cloud.begun.clear()
    home, about = store.folder(fresh), store.load(fresh)
    (home / "models/small").mkdir(parents=True)
    (home / "models/small/model.safetensors").write_bytes(b"w" * 1000)
    (home / "data").mkdir(exist_ok=True)
    for name in ("chosen", "private"):
        file = home / f"data/{name}.jsonl"
        file.write_text('{"messages": []}\n')
        about.resources.append(store.Resource(id=name, kind="training", name=name, path=f"data/{name}.jsonl", added="",
                                              sha256=store.digest(file), bytes=file.stat().st_size))  # fmt: skip
    about.notes = "A private note"
    store.save(about)
    fake = dict(s3=Storage(tmp_path / "s3"), sagemaker=Trainer(), logs=Logs())
    monkeypatch.setattr(cloud, "prices", lambda region: {"ml.g5.2xlarge": 1.5, "ml.g6e.2xlarge": 3.0})
    monkeypatch.setattr(cloud.pipelines, "command", lambda *a, **k: (None, []))
    monkeypatch.setattr(cloud, "locate", lambda name, kind="models": home / kind / name)
    monkeypatch.setattr(cloud, "source", lambda name: None)
    monkeypatch.setattr(cloud, "aws", lambda name, region=None: fake[name])
    monkeypatch.setattr(cloud, "place", lambda region=None: ("bucket", ROLE))
    cloud.change(dict(on=True))
    job = dict(id="a" * 32, pipeline="lora", experiment=fresh, cloud=12, values=dict(model="small", data="chosen", out="new"))
    before = set(jobs.JOBS.glob("*"))
    yield dict(job=job, home=home, **fake)
    cloud.begun.clear()
    for file in set(jobs.JOBS.glob("*")) - before:
        file.unlink()  # The job list of later tests must not meet these unfinished ones.
    shutil.rmtree(cloud.HOME, ignore_errors=True)


def finish(lab, name, files, state="Completed"):
    """The rented computer is done and has stored `files`."""
    file = lab["s3"].home / "results" / name / "output/model.tar.gz"
    file.parent.mkdir(parents=True)
    with tarfile.open(file, "w:gz") as out:
        for path, text in files.items():
            info = tarfile.TarInfo(path)
            info.size = len(text)
            out.addfile(info, io.BytesIO(text))
    lab["sagemaker"].runs[name].update(
        TrainingJobStatus=state, SecondaryStatus=state, BillableTimeInSeconds=60,
        ResourceConfig=dict(InstanceType="ml.g6e.2xlarge"),
        ModelArtifacts=dict(S3ModelArtifacts=f"s3://bucket/results/{name}/output/model.tar.gz"))  # fmt: skip


def test_is_off_and_asks_nobody_until_switched_on(monkeypatch):
    shutil.rmtree(cloud.HOME, ignore_errors=True)

    def outside(*_a, **_k):
        raise AssertionError("The lab went to the internet")

    monkeypatch.setattr(cloud.urllib.request, "urlopen", outside)
    monkeypatch.setattr(cloud, "aws", outside)
    now = client.get("/api/cloud").json()
    assert now["on"] is False and all(c["price"] is None for c in now["computers"])
    reply = client.post("/api/cloud/plan", json=dict(experiment="EXP-001", pipeline="lora"))
    assert reply.status_code >= 400 and "switched off" in reply.text


def test_settings_are_checked(lab):
    assert client.put("/api/cloud", json=dict(hours=2)).json()["hours"] == 2
    for wrong in (dict(region="moon-1"), dict(computer="ml.p5.48xlarge"), dict(hours=500), dict(most=0), dict(key="secret")):
        assert client.put("/api/cloud", json=wrong).status_code >= 400
    assert cloud.settings()["hours"] == 2


def test_the_plan_says_what_it_costs_and_what_leaves(lab, monkeypatch):
    j = lab["job"]
    plan = cloud.plan("lora", j["values"], j["experiment"])
    assert plan["most"] == 12 and [s["name"] for s in plan["sends"][1:]] == ["chosen", "small"] and not plan["fetches"]
    monkeypatch.setattr(cloud, "source", lambda name: dict(repo="a/b", revision="1", files={}))
    assert cloud.plan("lora", j["values"], j["experiment"])["fetches"] == ["small"]


def test_refuses_what_costs_too_much_or_must_stay_here(lab):
    j = lab["job"]
    cloud.allow(j, j["experiment"])
    with pytest.raises(ValueError, match="you agreed to"):
        cloud.allow(j | dict(cloud=11), j["experiment"])
    cloud.change(dict(hours=10))
    with pytest.raises(ValueError, match="Your limit"):
        cloud.allow(j | dict(cloud=100), j["experiment"])
    cloud.change(dict(hours=1, computer="ml.g7e.2xlarge"))
    with pytest.raises(ValueError, match="no price"):
        cloud.allow(j, j["experiment"])
    cloud.change(dict(computer="ml.g5.2xlarge"))
    with pytest.raises(ValueError, match="Only training"):
        cloud.plan("prune", j["values"], j["experiment"])
    store.update(j["experiment"], dict(local_only=True))
    with pytest.raises(ValueError, match="stay on this computer"):
        cloud.plan("lora", j["values"], j["experiment"])


def test_only_the_chosen_files_are_packed(lab, tmp_path):
    j, target = lab["job"], tmp_path / "x.tar.gz"
    first = cloud.pack("lora", j["values"], j["experiment"], target)
    with tarfile.open(target) as t:
        names = t.getnames()
        plan = t.extractfile(next(n for n in names if n.startswith("experiments/") and n.endswith("/experiment.yaml"))).read().decode()
    assert any(n.endswith("data/chosen.jsonl") for n in names) and not any("private" in n for n in names)
    assert "private" not in plan.lower() and "lab/cloud.py" in names
    allowed = ("lab/", "library/", "experiments/", "pyproject.toml", "uv.lock", "README.md")
    assert all(n.startswith(allowed) for n in names) and not any(n.startswith("library/inbox/") for n in names)
    assert cloud.pack("lora", j["values"], j["experiment"], target) == first
    assert cloud.pack("lora", j["values"] | dict(lr=1), j["experiment"], target) != first


def test_the_order_is_one_that_aws_accepts(lab):
    """The real AWS package checks every name and type of the order. Nothing is sent."""
    sagemaker = boto3.client("sagemaker", region_name="us-east-1", aws_access_key_id="x", aws_secret_access_key="x")
    for spot in (True, False):
        ask = cloud.request("neuroslm-exp-001-abc-2", "bucket", ROLE, cloud.settings() | dict(spot=spot), dict(lab="runs/x"))
        with Stubber(sagemaker) as stub:
            stub.add_response("create_training_job", dict(TrainingJobArn="arn:aws:sagemaker:us-east-1:123456789012:training-job/x"), ask)
            sagemaker.create_training_job(**ask)
        limit = ask["StoppingCondition"]
        assert limit["MaxRuntimeInSeconds"] == 4 * 3600 and ask["ResourceConfig"]["InstanceCount"] == 1
        assert ("MaxWaitTimeInSeconds" in limit) == spot
        assert ask["CheckpointConfig"]["S3Uri"].endswith("/neuroslm-exp-001-abc")  # Shared by every try.


def test_a_run_is_sent_once_and_brought_back(lab, monkeypatch):
    j = lab["job"]
    name = cloud.send(j, lab["sagemaker"])
    assert any(k.startswith("models/small-") for k in lab["s3"].sent)
    many = len(lab["s3"].sent)
    assert cloud.send(j, lab["sagemaker"]) == name and len(lab["s3"].sent) == many  # Start again finds it.
    finish(lab, name, {"adapters/new/weights": b"abc"})
    (jobs.JOBS / f"{j['id']}.json").parent.mkdir(parents=True, exist_ok=True)
    (jobs.JOBS / f"{j['id']}.json").write_text(json.dumps(j))
    monkeypatch.setattr(cloud, "watch", lambda s, n: s.runs[n])
    cloud.run(j["id"])
    assert (lab["home"] / "adapters/new/weights").read_bytes() == b"abc"
    assert not [p for p in (lab["home"] / "adapters").iterdir() if p.name.startswith(".")]


def test_a_failed_or_forgotten_run_gets_a_new_number(lab):
    j, s = lab["job"], lab["sagemaker"]
    first = cloud.send(j, s)
    s.runs[first].update(TrainingJobStatus="Failed")
    second = cloud.send(j, s)
    assert (first[-2:], second[-2:]) == ("-1", "-2") and first[:-1] == second[:-1]
    # Finished, but the result was tidied away in the storage.
    s.runs[second].update(TrainingJobStatus="Completed", ModelArtifacts=dict(S3ModelArtifacts="s3://bucket/gone"))
    assert cloud.send(j, s).endswith("-3")


def test_the_agreed_price_is_checked_again_at_the_start(lab):
    cloud.change(dict(hours=5))
    with pytest.raises(ValueError, match="you agreed to"):
        cloud.send(lab["job"], lab["sagemaker"])
    assert not lab["s3"].sent and not lab["sagemaker"].runs


def test_a_result_cannot_write_outside_its_folder(lab):
    name = cloud.send(lab["job"], lab["sagemaker"])
    finish(lab, name, {"../../escaped": b"x", "adapters/new/weights": b"abc"})
    with pytest.raises(tarfile.TarError):
        cloud.bring(lab["sagemaker"].runs[name], lab["job"])
    assert not (lab["home"] / "adapters/new").exists()


def test_a_lost_connection_does_not_end_the_watch(lab, monkeypatch, capsys):
    monkeypatch.setattr(cloud.time, "sleep", lambda s: None)
    away, answers = EndpointConnectionError(endpoint_url="https://x"), []

    class Shaky(Trainer):
        def describe_training_job(self, TrainingJobName):
            answers.append(1)
            if len(answers) < 5:
                raise away
            return dict(TrainingJobStatus="Completed", SecondaryStatus="Completed")

    assert cloud.watch(Shaky(), "x")["TrainingJobStatus"] == "Completed"
    assert "trying again" in capsys.readouterr().out
    lab["sagemaker"].broken = NoCredentialsError()
    with pytest.raises(ValueError, match="aws login.*goes on in the cloud"):
        cloud.watch(lab["sagemaker"], "x")


def test_stop_stops_the_rented_computer_first(lab):
    j, s = lab["job"], lab["sagemaker"]
    cloud.stop(j["id"])  # Nothing was started yet.
    name = cloud.send(j, s)
    cloud.stop(j["id"])
    assert s.stopped == [name]
    s.runs.clear()
    with pytest.raises(ValueError, match="Press Stop again"):
        cloud.stop(j["id"])
    s.broken = no("AccessDenied", "Not you")
    with pytest.raises(ValueError, match=name):
        cloud.stop(j["id"])


def test_a_run_that_could_not_be_stopped_is_still_watched(monkeypatch):
    def broken(_):
        raise ValueError("No answer")

    monkeypatch.setattr(cloud, "stop", broken)
    job = dict(id="b" * 32, status="running", lane="cloud")
    monkeypatch.setitem(jobs.live, job["id"], dict(job=job, process=None))
    with pytest.raises(ValueError):
        jobs.stop(job["id"])
    assert job["status"] == "running" and job["id"] in jobs.live


def test_a_cloud_job_goes_into_its_own_lane(lab, monkeypatch):
    monkeypatch.setattr(jobs, "planned", lambda items, e: [(i, dict(id="lora", name="LoRA", module="train"), ["python", "-u", "x"], []) for i in items])
    taken, done = [], threading.Event()
    monkeypatch.setattr(jobs, "run", lambda lane, job, args: (taken.append((lane, args)), done.set()))
    j = lab["job"]
    made = jobs.batch([dict(pipeline="lora", values=j["values"], cloud=12)], j["experiment"])[0]
    assert done.wait(10)
    assert taken[0][0] == "cloud" and taken[0][1][2:] == ["-m", "lab.cloud", "run", f"--job={made['id']}"]
    with pytest.raises(ValueError, match="you agreed to"):
        jobs.batch([dict(pipeline="lora", values=j["values"], cloud=5)], j["experiment"])


def test_reads_the_public_price_list(monkeypatch):
    shutil.rmtree(cloud.HOME, ignore_errors=True)
    text = '\n'.join(['"FormatVersion","v1.0"', '"SKU","TermType","Unit","PricePerUnit","Instance Type"',
                      '"1","OnDemand","Hrs","2.80","ml.g6e.2xlarge-Training"', '"2","OnDemand","Hrs","9.99","ml.g6e.2xlarge-Hosting"',
                      '"3","Reserved","Hrs","1.00","ml.g5.2xlarge-Training"'])  # fmt: skip
    asked = []
    monkeypatch.setattr(cloud.urllib.request, "urlopen", lambda url, timeout: asked.append(url) or io.BytesIO(text.encode()))
    assert real_prices("us-east-1") == real_prices("us-east-1") == {"ml.g6e.2xlarge": 2.8} and len(asked) == 1
    monkeypatch.setattr(cloud.urllib.request, "urlopen", lambda url, timeout: io.BytesIO(b"nothing"))
    with pytest.raises(ValueError, match="Without a price nothing starts"):
        real_prices("eu-west-1")
    shutil.rmtree(cloud.HOME, ignore_errors=True)


def test_the_check_says_what_is_missing(lab, monkeypatch):
    class Nobody:
        def get_caller_identity(self):
            raise NoCredentialsError()

    monkeypatch.setattr(cloud, "aws", lambda name, region=None: Nobody())
    found = cloud.check()
    assert not found["ready"] and [s["ok"] for s in found["steps"]] == [True, False] and "aws login" in found["steps"][1]["text"]

    class Fine:
        limit = 0

        def get_caller_identity(self):
            return dict(Account="123456789012")

        def get_paginator(self, _):
            return self

        def paginate(self, **_):
            return [dict(Quotas=[dict(QuotaName="ml.g6e.2xlarge for spot training job usage", Value=self.limit)])]

    fine = Fine()
    monkeypatch.setattr(cloud, "aws", lambda name, region=None: fine)
    assert "ask for 1" in cloud.check()["steps"][3]["text"]
    fine.limit = 1
    found = cloud.check()
    assert found["ready"] and "123456789012" not in json.dumps(found)


def test_a_private_experiment_is_kept_out_of_git(fresh):
    file = store.folder(fresh) / ".gitignore"
    store.update(fresh, dict(local_only=True))
    assert "\n*\n" in file.read_text()
    store.update(fresh, dict(local_only=False))
    assert not file.exists()
    file.write_text("mine")
    store.update(fresh, dict(name="Another name"))
    assert file.read_text() == "mine"


def test_every_cloud_pipeline_exists_and_trains():
    assert all(pipelines.BY_ID[p]["group"] == "Train" for p in cloud.PIPELINES)
