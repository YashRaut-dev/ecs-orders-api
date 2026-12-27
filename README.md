# CivicFix on AWS ECS Fargate

A prototype for reporting local civic problems (potholes, garbage, broken streetlights, water leaks), built to practise Docker, Terraform and CI/CD on AWS.

## Architecture

```mermaid
flowchart LR
    U[User] -->|HTTP 80| ALB[Application Load Balancer]
    subgraph VPC[VPC, 2 availability zones]
        ALB -->|8000| T1[Fargate task]
        ALB -->|8000| T2[Fargate task]
    end
    GH[GitHub Actions] -->|OIDC| IAM[IAM deploy role]
    GH -->|push image| ECR[Amazon ECR]
    GH -->|update service| ECS[ECS service]
    ECR -->|pull image| T1
    ECR -->|pull image| T2
    CW[CloudWatch alarm] --> SNS[SNS email]
```

## What it uses

- **Docker:** Python Flask app served by Gunicorn, running as a non-root user
- **Terraform:** two stacks with state in S3 and lock files
  - `terraform/base`: ECR, IAM roles, GitHub OIDC provider
  - `terraform/app`: VPC, load balancer, ECS Fargate, auto scaling, alarm
- **GitHub Actions:** builds, pushes and deploys on every change to `app/`, with no stored AWS keys
- **Reliability:** 2 to 4 tasks based on request count, deployment circuit breaker with rollback, email alarm when fewer than 2 targets are healthy

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/` | Web page |
| GET | `/info` | Container host name and version |
| GET | `/health` | Health check |
| GET, POST | `/orders` | List and create reports (`{"item": "..."}`) |

## How to deploy

You need Docker, the AWS CLI, Terraform 1.11 or newer, and an S3 bucket for Terraform state. Region: `ap-south-1`.

1. In `terraform/base/terraform.tfvars`, set `github_owner_id` and `github_repo_id`. For a fork, also set `github_owner` and `github_repo`.
2. `terraform init -backend-config="bucket=YOUR_BUCKET"` then `terraform apply` in `terraform/base`.
3. Build the image and push it to the ECR repository as `latest`.
4. In `terraform/app/terraform.tfvars`, set `alert_email`. Run the same two Terraform commands there.
5. Add the repository variable `AWS_DEPLOY_ROLE_ARN` in GitHub, then push to `main`.

## Results

### 1. The web page
Users pick a problem and a location. The footer shows which container replied and the Git commit that is running.

![CivicFix web page](docs/app.png)

### 2. Load balancing across two containers
The load balancer sends traffic only to targets that pass the `/health` check. Both Fargate tasks are healthy.

![Two healthy targets](docs/targets.png)

### 3. Automatic deployment with GitHub Actions
The first deployment was applied by Terraform, so the version reads `manual` (this was the plain API, before the web page was added):

![Version manual](docs/first-deploy.png)

A push to `main` then ran the pipeline, which signed in with OIDC, built the image and updated ECS:

![Successful workflow run](docs/pipeline.png)

The running version changed to the commit ID, showing that the new code was live:

![Version showing the commit ID](docs/pipeline-version.png)

### 4. Auto scaling
Under a 6-minute load test, the healthy containers rose from 2 to 4. The graph uses UTC time.

![Healthy targets rising from 2 to 4](docs/scaling.png)

### 5. Alarm and email alert
To test the alarm, auto scaling was paused and the service was reduced to 1 task. The alarm changed to ALARM, sent an email, and returned to OK after 2 tasks were restored.

![Alarm history graph](docs/alarm.png)

![Alarm email](docs/alarm-email.png)

## Cost

About 0.07 USD per hour (an estimate) while the app stack is running. It is destroyed after each session with `terraform destroy`.

## Limitations and what I would change in production

- Reports are kept in memory, so each container has its own list and it is lost on restart. Use DynamoDB.
- Reports are not sent to any authority.
- HTTP only and no sign-in. Add HTTPS, authentication and rate limiting.
- Tasks run in public subnets to avoid NAT Gateway cost. Use private subnets.
- Terraform runs from my laptop. Run it through the pipeline.
