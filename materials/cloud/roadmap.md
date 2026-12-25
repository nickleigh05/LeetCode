# Cloud Roadmap

*Build one small app, then move it onto AWS a piece at a time.*

[🗺 DSA Roadmap](../../roadmap.md) · [🗺 System Design](../system-design/roadmap.md)

---

The app is the [URL shortener](../sd-practice/01-url-shortener.md), the first design on the ladder. Every stage below adds one layer to it, so you always have something running. Keep its code in a repo of its own.

**Before starting:** [Terminal basics](../guides/terminal-basics.md) · [Git basics](../guides/git-basics.md) · [System Design 00a–00d](../system-design/00a-internet.md). Any language works for the app.

<details>
<summary><b>The Map</b> — each system design box and the AWS service behind it</summary>

| Box on the whiteboard | AWS service | Lesson |
|---|---|---|
| App servers | ECS on Fargate, EC2, Lambda | [Servers & Scaling](../system-design/00c-servers-scaling.md) |
| Load balancer | Application Load Balancer | [Load Balancing](../system-design/03-load-balancing.md) |
| SQL database | RDS | [SQL vs NoSQL](../system-design/04-databases-at-scale.md) |
| Key-value database | DynamoDB | [Databases 101](../system-design/00d-databases-101.md) |
| Cache | ElastiCache | [Caching](../system-design/02-caching.md) |
| Queue | SQS | [Queues & Streams](../system-design/05-queues-streams.md) |
| Pub/sub | SNS, EventBridge | [Queues & Streams](../system-design/05-queues-streams.md) |
| Blob storage | S3 | [Specialized Infra](../system-design/11-specialized-infra.md) |
| CDN | CloudFront | [Specialized Infra](../system-design/11-specialized-infra.md) |
| DNS | Route 53 | [How the Internet Works](../system-design/00a-internet.md) |

</details>

<details>
<summary><b>What Costs Money</b> — read this before creating anything</summary>

**New accounts run on credits.** Accounts opened since 15 July 2025 get $100, plus up to $100 more for finishing setup activities. The free plan ends after 6 months or when the credits run out, whichever comes first. AWS then closes the account and keeps the data for 90 days in case you upgrade. ([Free Tier FAQs](https://aws.amazon.com/free/free-tier-faqs/))

**These bill by the hour even when nobody uses them.** US East prices, so check your own region:

| Resource | While idle | Instead |
|---|---|---|
| [NAT gateway](https://aws.amazon.com/vpc/pricing/) | ~$33/month each | Skip it while learning. Use public subnets with strict security groups, or VPC endpoints |
| [Load balancer](https://aws.amazon.com/elasticloadbalancing/pricing/) | ~$16/month | Create it when you need it, delete it the same day |
| [Database](https://aws.amazon.com/rds/postgresql/pricing/) | Depends on size | Smallest size, one zone. A stopped RDS instance starts itself again after 7 days |
| [Public IPv4 address](https://aws.amazon.com/vpc/pricing/) | ~$4/month each | Release the ones you aren't using |

**Two habits:** tear down what you built at the end of each session, and check the bill the next day. A budget alert only tells you. It doesn't stop the spending.

</details>

---

<details>
<summary><b>00 · Account Safety</b> — do this first, in one sitting</summary>

- [ ] **Lock the root user** — Turn on MFA, make sure it has no access keys, then stop using it. [Docs](https://docs.aws.amazon.com/IAM/latest/UserGuide/enable-mfa-for-root.html)
- [ ] **Set a budget alert** — $5 a month, emailed at 50% and 100%. [Docs](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-create.html)
- [ ] **Learn IAM** — Users, roles, policies, and least privilege. [Docs](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
- [ ] **Sign in from the terminal** — Use short-lived credentials, not a permanent key in a file. [Docs](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sso.html)

**Done when:** `aws sts get-caller-identity` works, and what it prints isn't the root user.

</details>

<details>
<summary><b>01 · Containers</b> — the same app on every machine</summary>

- [ ] **Write the app** — `POST /urls` and `GET /{code}`, with links stored in Postgres and settings read from environment variables.
- [ ] **Dockerfile** — Images, layers, and why the order of the lines matters. [Docs](https://docs.docker.com/learn/)
- [ ] **Docker Compose** — App and Postgres started together with one command. [Docs](https://docs.docker.com/compose/gettingstarted/)
- [ ] **Smaller image** — Multi-stage build, non-root user, `.dockerignore`. [Docs](https://docs.docker.com/build/building/multi-stage/)

**Done when:** `docker compose up` on a fresh clone gives a working shortener.

</details>

<details>
<summary><b>02 · Compute</b> — three ways to run code</summary>

- [ ] **EC2 by hand** — One virtual machine, SSH in, run the container. Do it once to see what the other two save you from. [Docs](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/EC2_GetStarted.html)
- [ ] **Push the image to ECR** — AWS's private image registry. [Docs](https://docs.aws.amazon.com/AmazonECR/latest/userguide/getting-started-cli.html)
- [ ] **ECS on Fargate** — Run the image without managing a server. Task, service, cluster. [Docs](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/getting-started-fargate.html)
- [ ] **Lambda** — One function on a schedule that deletes expired links. [Docs](https://docs.aws.amazon.com/lambda/latest/dg/getting-started.html)

| | You manage | Fits |
|---|---|---|
| **EC2** | The whole machine | Full control, unusual software |
| **Fargate** | The container | Web apps that are always on |
| **Lambda** | The function | Short or occasional work, traffic that drops to zero |

**Done when:** the container answers from Fargate, and you can say why you wouldn't pick the other two.

</details>

<details>
<summary><b>03 · Storage & Databases</b> — where the state lives</summary>

- [ ] **RDS Postgres** — Move the links out of the container's database. [Docs](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/CHAP_GettingStarted.CreatingConnecting.PostgreSQL.html)
- [ ] **Restore a backup** — Delete a row, then bring it back from an earlier point in time. A backup you've never restored is a guess. [Docs](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PIT.html)
- [ ] **S3 and presigned URLs** — Upload a file straight from the browser, never through the app. [Docs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)
- [ ] **DynamoDB** — Store the same links by key, and compare. A shortener only ever looks up by code. [Docs](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/GettingStartedDynamoDB.html)

**Done when:** you can kill every container and lose no links.

</details>

<details>
<summary><b>04 · Networking</b> — who can reach what</summary>

- [ ] **VPC and subnets** — Public, private, and what a route table does. [Docs](https://docs.aws.amazon.com/vpc/latest/userguide/how-it-works.html)
- [ ] **Security groups** — The database accepts connections from the app and nothing else. [Docs](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html)
- [ ] **Load balancer** — Two copies of the app in two zones, behind one address, with health checks. [Docs](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/introduction.html)
- [ ] **Domain and HTTPS** — Route 53 for the name, a free ACM certificate for TLS. [Docs](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/create-https-listener.html)
- [ ] **CloudFront** — Serve the static files from the edge. [Docs](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/GettingStarted.html)

**Done when:** the app answers over HTTPS, stays up when you kill one copy, and the database can't be reached from your laptop.

</details>

<details>
<summary><b>05 · Infrastructure as Code</b> — stop clicking</summary>

- [ ] **Terraform basics** — Providers, resources, `plan`, `apply`, `destroy`. [Docs](https://developer.hashicorp.com/terraform/tutorials/aws-get-started)
- [ ] **Rebuild stages 02–04 as code** — Delete what you made by hand first.
- [ ] **Remote state** — State in S3 with locking, never in Git, because it can contain secrets. [Docs](https://developer.hashicorp.com/terraform/language/backend/s3)
- [ ] **Variables and modules** — One definition, two environments.

**Done when:** `terraform destroy` then `terraform apply` brings the whole system back.

</details>

<details>
<summary><b>06 · CI/CD</b> — a push becomes a deploy</summary>

- [ ] **Test on every pull request** — GitHub Actions runs the tests and builds the image. [Docs](https://docs.github.com/en/actions/get-started/quickstart)
- [ ] **Connect GitHub to AWS with OIDC** — No AWS keys stored in GitHub, and only your main branch can deploy. [Docs](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws)
- [ ] **Deploy on merge** — Push the image, update the service, tag it with the commit.
- [ ] **Roll back** — Ship a broken version on purpose and let ECS undo it. [Docs](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-circuit-breaker.html)

**Done when:** a merge reaches the live site untouched, and a bad one never takes it down.

</details>

<details>
<summary><b>07 · Running It</b> — know it's broken before a user tells you</summary>

- [ ] **Logs** — Structured, searchable, and free of secrets. [Docs](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/using_awslogs.html)
- [ ] **Metrics and alarms** — Request rate, error rate, slowest 1% of requests. Alarm on what a user would notice. [Docs](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Alarms.html)
- [ ] **Secrets** — The database password in Secrets Manager, not in the image or the repo. [Docs](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html)
- [ ] **Autoscaling** — Load-test your own app and watch it add copies. [Docs](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/service-auto-scaling.html)

**Done when:** you break the app and the alarm email arrives before you go looking.

</details>

<details>
<summary><b>08 · Final Project</b> — the URL shortener, live</summary>

Work the [design](../sd-practice/01-url-shortener.md) on paper first, then build what your estimates call for and nothing more.

- [ ] A short link redirects over HTTPS on a real domain.
- [ ] Only the load balancer can be reached from the internet.
- [ ] A merge deploys it, and a bad version rolls back by itself.
- [ ] An alarm fires when errors rise.
- [ ] One command builds everything, and one command removes it.
- [ ] The README has a diagram, the monthly cost, and what breaks first at 10× the traffic.

**Then add one:** a [cache](../system-design/02-caching.md) for hot links, click counts through a [queue](../system-design/05-queues-streams.md), or a [rate limiter](../sd-practice/02-rate-limiter.md).

</details>
