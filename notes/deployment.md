# Live URLs
Flask + Memory:   https://memory.counteros.space/
Flask + SQLite:   https://sqlite.counteros.space/
Flask + Postgres: https://postgres.counteros.space/

```
ssh -tt -p 2222 -i PATH_TO_CLI_SSH_PRIVATE_KEY cli@counteros.space
ssh -tt -p 2223 -i PATH_TO_CLI_SSH_PRIVATE_KEY cli@counteros.space
ssh -tt -p 2224 -i PATH_TO_CLI_SSH_PRIVATE_KEY cli@counteros.space
```

Elastic IP:
13.185.157.42

SSH command:
ssh -i "~/projects/counter-os/.ssh/counter-os-derick-mbp.pem" ubuntu@13.185.157.42




# SSH Connection Info
Ensure .pem is not publicly viewable with:
```
chmod 400 "counter-os-derick-mbp.pem"
```

Connect to instance using its public DNS with:
```
ssh -i "~/projects/counter-os/.ssh/counter-os-derick-mbp.pem" \
ubuntu@ec2-3-133-101-68.us-east-2.compute.amazonaws.com
```





# Fresh EC2 Instance Setup
## Clone CounterOS Code
Clone counter-os repo with:
```
git clone https://github.com/derickdowney/counter-os
```

## Python/Dev Setup
UPDATE PYTEST TEST CONTAINERS AREN'T WORKING. COMMITING COVERAGE IN GIT FOR NOW.
How to copy html coverage contents from counter-os code:
```
sudo cp -a /home/ubuntu/counter-os/htmlcov/. /var/www/coverage/
```

To run pytest and generate latest code coverage report:
```
sudo apt install python3
curl -LsSf https://astral.sh/uv/install.sh | sh
uv sync --frozen
uv run tests
```

## Install Docker Engine
Install Docker engine with:
```
# Add Docker's official GPG key:
sudo apt update
sudo apt install ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

# Add the repository to Apt sources:
sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF

sudo apt update
```

Install Docker packages:
```
sudo apt install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

Verify it works with:
```
sudo docker run hello-world
```

Add ubuntu user to "docker" group:
```
sudo usermod -aG docker ubuntu
```

Exit then reconnect to SSH session in order for "group" to be applied:
```
exit
```

## Set up Nginx
Install nginx:
```
sudo apt install nginx -y
```

Start nginx:
```
sudo systemctl start nginx
```

Ensure nginx always starts up after reboot:
```
sudo systemctl enable nginx
```

Ensure it's working:
```
sudo systemctl status nginx
```

Pull latest nginx config and copy to etc location:
```
cd ~/counter-os
git pull
sudo cp nginx/counter-os /etc/nginx/sites-available/counter-os
```

Create symbolic link from sites-available to sites-enabled (on EC2 instance):
```
sudo ln -s /etc/nginx/sites-available/counter-os /etc/nginx/sites-enabled/
```

Remove the default "ubuntu" symbolic link from sites-enabled:
```
sudo rm /etc/nginx/sites-enabled/default
```

Check for configuration errors:
```
sudo nginx -t
```

Reload nginx:
```
sudo systemctl reload nginx
```

Test locally and confirm 200 status codes with:
```
curl -I http://localhost/memory/
curl -I http://localhost/sqlite/
curl -I http://localhost/postgres/
```

## SSL Encryption Forcing
Create backup of current nginx config:
```
sudo snap install --classic certbot
```

Make command available:
```
sudo ln -s /snap/bin/certbot /usr/local/bin/certbot
```

Ensure command available with:
```
certbot --version
```

Request one certificate for all three hosts:
```
sudo certbot --nginx \
    -d memory.counteros.space \
    -d sqlite.counteros.space \
    -d postgres.counteros.space
```

# New Release Deployment Steps
## Transfer latest .env files
Copy over latest .env files by running this command on Mac (not in EC2 instance):
```
scp -i "~/projects/counter-os/.ssh/counter-os-derick-mbp.pem" \
-r ~/projects/counter-os/.env_docker \
ubuntu@ec2-3-133-101-68.us-east-2.compute.amazonaws.com:~/counter-os/
```

## Delete all existing containers
```
sudo docker compose down --rmi all --volumes --remove-orphans
```

## Build "counter-os" container
```
sudo docker compose build counter-os
```

## Start all "counter-os" containers
```
sudo docker compose up -d
```

