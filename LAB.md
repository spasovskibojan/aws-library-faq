# Lab: deploy, break, fix, delete (1 hour)

Do everything in one region. These steps use **Europe (Stockholm), eu-north-1**, the region AWS assigned to the account. If yours is different, change it in the commands too. Never click "Upgrade plan".

## 0. Safety (5 min)
1. Turn on MFA for your login.
2. Budgets > create a "Zero spend" budget with your email. It warns you; it does not stop spending. Confirm the address in the email AWS sends, or no alerts arrive.

## 1. S3: the files (5 min)
1. Create a bucket: `library-faq-` plus random letters. Keep "Block all public access" on.
2. Upload `app.py`, `Dockerfile`, `requirements.txt` and `faq.json`.

## 2. IAM: the permissions (10 min)
1. IAM > Roles > Create role > AWS service > EC2.
2. Attach `AmazonSSMManagedInstanceCore` (terminal without SSH) and `CloudWatchAgentServerPolicy` (logs).
3. Name it `library-faq-role` and create it.
4. Open the role > Add permissions > Create inline policy > JSON. Paste `iam/read-bucket-policy.json` with your bucket name. Name it `read-bucket`.

## 3. EC2: the server (10 min)
1. Launch instance, name `library-faq`, Amazon Linux 2023, `t3.micro`. Both must say "Free tier eligible".
2. Key pair: "Proceed without a key pair".
3. Network: **untick** "Allow SSH traffic". Keep the public IP on.
4. Storage: keep the default 8 GB.
5. Advanced details > IAM instance profile: `library-faq-role`.
6. Launch, wait about 3 minutes, then Connect > SSM Session Manager > Connect. The warning that port 22 is closed is expected.

## 4. Docker: the app (10 min)
Put your bucket name in the first line, then paste:

```bash
export FAQ_BUCKET=YOUR-BUCKET
sudo dnf install -y docker && sudo systemctl enable --now docker
mkdir -p ~/library-faq && cd ~/library-faq
for file in app.py Dockerfile requirements.txt; do aws s3 cp "s3://$FAQ_BUCKET/$file" .; done
sudo docker build -t library-faq .
```

When the build is finished, paste:

```bash
sudo docker run -d --name library-faq \
  -p 127.0.0.1:8000:8000 \
  -e FAQ_BUCKET="$FAQ_BUCKET" -e AWS_DEFAULT_REGION=eu-north-1 \
  --log-driver awslogs \
  --log-opt awslogs-region=eu-north-1 \
  --log-opt awslogs-group=library-faq \
  --log-opt awslogs-create-group=true \
  library-faq
sleep 5
curl -s localhost:8000/health; echo
curl -s localhost:8000/faq; echo
```

You should see `{"status":"ok"}` and the FAQ. Take a screenshot.

## 5. Break it, find it, fix it (10 min)
1. IAM > `library-faq-role` > delete the policy `read-bucket`. Wait a minute.
2. Run `curl -s localhost:8000/faq`. You should see "FAQ storage unavailable".
3. CloudWatch > Log management > `library-faq` > open the log stream. Filter the events by "AccessDenied". Take a screenshot.
4. Add the policy again, wait a minute, run curl again.

## 6. Delete everything (5 min, never skip)
1. EC2 > terminate the instance. Check that Volumes and Elastic IPs are empty.
2. S3 > empty the bucket and delete it.
3. CloudWatch > delete the log group `library-faq`.
4. IAM > delete `library-faq-role`.
5. Check Billing the next day.

## If something fails
- Session Manager does not connect: wait 5 minutes, then check that the role is attached to the server.
- "Unable to locate credentials" in the logs: EC2 > Actions > Instance settings > Modify instance metadata options > hop limit 2.
