# KAJAL OS — Reference Anaconda Kickstart (Phase 2 ISO Installer)
# SECURITY: Never commit plaintext passwords, LUKS passphrases, or real SSH keys here.
# During Phase 2 interactive VM installs, Anaconda prompts the user for the LUKS2 passphrase
# and local account password.

# Localization (defaults to English, changeable by user in installer UI)
lang en_US.UTF-8
keyboard us
timezone UTC --utc

# Security posture: SELinux enforcing, sshd disabled, firewall active via kajal-nftables.service
selinux --enforcing
services --disabled=sshd,firewalld --enabled=kajal-nftables,auditd

# Lock root account by default (sudo via wheel user)
rootpw --lock

# Partitioning layout for isolated VM disk (interactive confirmation recommended)
# Note: Replace with explicit disk target ONLY inside an isolated VM test environment.
bootloader --location=mbr --append="init_on_alloc=1 init_on_free=1 slab_nomerge pti=on lockdown=integrity module.sig_enforce=1"
clearpart --all --initlabel --disklabel=gpt
part /boot/efi --fstype=efi --size=600
part /boot --fstype=ext4 --size=1024
part / --fstype=ext4 --grow --encrypted --luks-version=luks2 --pbkdf=argon2id

# Networking: DHCP on link, no unsolicited services
network --bootproto=dhcp --device=link --activate --onboot=on
