# AWS Library FAQ

A small FastAPI service on AWS that serves a library's FAQ from a private S3 bucket. I deployed it to learn the AWS basics hands-on: EC2, S3, IAM, CloudWatch and Session Manager.

It is a practice project, not a production system. The server ran only for the exercise, so there is no live demo.

## Architecture

```mermaid
flowchart LR
    me[Browser terminal] -->|Session Manager| ec2
    subgraph ec2[EC2 t3.micro, no open inbound ports]
        app[Docker container: FastAPI]
    end
    app -->|s3:GetObject| s3[(Private S3 bucket: faq.json)]
    app -->|container logs| cw[CloudWatch Logs]
    role[IAM role] -.->|temporary credentials| ec2
```

| Endpoint | Returns |
|---|---|
| `GET /health` | `{"status": "ok"}` if the app is running. It does not check S3. |
| `GET /faq` | The questions and answers from S3, or a `502` if S3 cannot be read. |

## Decisions

| Decision | Why |
|---|---|
| IAM role, no access keys | The server gets temporary credentials, so there is no secret in the code or the image. |
| `s3:GetObject` on one bucket only | Least privilege: the app can read its files and do nothing else in S3. |
| Session Manager, no SSH | No key pair to manage and no inbound port to protect. |
| App bound to `127.0.0.1` | Nothing is reachable from the internet during practice. |
| Short error for the user, details in the logs | The response does not leak AWS details, and the cause is still easy to find. |

## Break and fix

After the service worked, I removed its S3 permission on purpose to see what a real permission error looks like.

1. **Symptom:** `/faq` returned `{"detail":"FAQ storage unavailable"}`, while `/health` still returned `ok`.
2. **Cause:** CloudWatch showed `AccessDenied` on `s3:GetObject`, "because no identity-based policy allows the s3:GetObject action".
3. **Fix:** I added the [bucket policy](iam/read-bucket-policy.json) back to the role. `/faq` worked again without a code change or a restart.

![CloudWatch log event with the AccessDenied error](docs/access-denied-log.png)

**Lesson:** a health check that only proves the process is running can stay green while the feature users need is broken.

## Run the tests

The tests use a stubbed S3 client, so they need no AWS account. Python 3.13:

```bash
pip install -r requirements-dev.txt
pytest
```

They cover the health check, reading the FAQ, and the missing-permission case.

## Deploy it

[LAB.md](LAB.md) has every step, from an empty account to deleting all resources.

## What production would need

- Image in ECR, with at least two copies on ECS Fargate behind a load balancer with HTTPS
- Infrastructure as code and deployment from CI, instead of console clicks
- A CloudWatch alarm on `/faq` errors, and a log retention limit
- Caching, so that not every request reads from S3
