#!/bin/bash
# Install Fluent Bit on Amazon Linux 2 / 2023 or Ubuntu

# Setup Fluent Bit repository (example for Amazon Linux / RedHat)
cat <<EOF > /etc/yum.repos.d/fluent-bit.repo
[fluent-bit]
name = Fluent Bit
baseurl = https://packages.fluentbit.io/amazonlinux/2/\$basearch/
gpgcheck=1
gpgkey=https://packages.fluentbit.io/fluentbit.key
enabled=1
EOF

yum install -y fluent-bit

# Create configuration
cat <<EOF > /etc/fluent-bit/fluent-bit.conf
[SERVICE]
    Flush        1
    Daemon       Off
    Log_Level    info

[INPUT]
    Name         tail
    Path         /var/log/messages
    Tag          ec2.system

[INPUT]
    Name         tail
    Path         /var/log/secure
    Tag          ec2.auth

[OUTPUT]
    Name         loki
    Match        ec2.*
    Host         <YOUR_LOKI_ENDPOINT>
    Port         3100
    labels       job=ec2-logs, instance_id=\$(curl -s http://169.254.169.254/latest/meta-data/instance-id)

[OUTPUT]
    Name         opensearch
    Match        ec2.*
    Host         <YOUR_OPENSEARCH_ENDPOINT>
    Port         9200
    Index        ec2-logs
    HTTP_User    admin
    HTTP_Passwd  admin
    tls          On
EOF

systemctl enable fluent-bit
systemctl start fluent-bit
