from pathlib import Path

from jtmt_forecast.storage.s3 import S3StorageAdapter


class FakePaginator:
    def __init__(self, objects):
        self.objects = objects

    def paginate(self, Bucket, Prefix):
        contents = [{"Key": key} for key in self.objects if key.startswith(Prefix)]
        yield {"Contents": contents}


class FakeS3:
    def __init__(self):
        self.store = {}

    def get_paginator(self, name):
        return FakePaginator(self.store)

    def download_file(self, bucket, key, filename):
        Path(filename).parent.mkdir(parents=True, exist_ok=True)
        Path(filename).write_bytes(self.store[key])

    def upload_file(self, filename, bucket, key):
        self.store[key] = Path(filename).read_bytes()


def test_s3_adapter_stages_and_publishes_under_job_attempt(tmp_path):
    client = FakeS3()
    client.store["jobs/in/layer.shp"] = b"shp"
    client.store["jobs/in/layer.dbf"] = b"dbf"
    adapter = S3StorageAdapter(bucket="example-bucket", prefix="", client=client)
    staged = adapter.stage_inputs(Path("jobs/in"), tmp_path / "inputs")
    assert (staged / "layer.shp").read_bytes() == b"shp"
    outputs = tmp_path / "outputs"
    outputs.mkdir()
    (outputs / "result.csv").write_text("ok", encoding="utf-8")
    adapter.publish_outputs(outputs, Path("jobs/job-a/1"))
    assert client.store["jobs/job-a/1/result.csv"] == b"ok"


def test_core_package_does_not_import_boto3():
    import jtmt_forecast.pipeline.run_job as run_job
    import jtmt_forecast.forecast.population as population

    assert "boto3" not in run_job.__dict__
    assert "boto3" not in population.__dict__
