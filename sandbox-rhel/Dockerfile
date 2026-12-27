# Immagine di prova per la sezione RHEL: Rocky Linux 9, binariamente compatibile con RHEL 9.
# Prova di fattibilità: serve a misurare quali obiettivi RHCSA si possono esercitare in un container
# (vedi .breakfix/rhel/fattibilita.md). Non la usa ancora nessuno scenario né nessuna lezione.
FROM rockylinux/rockylinux:9

# Le immagini Rocky escludono la documentazione (tsflags=nodocs): l'obiettivo "usare man, info e
# /usr/share/doc" senza man page non si eserciterebbe.
RUN sed -i '/^tsflags=nodocs/d' /etc/dnf/dnf.conf \
    && dnf -y install --setopt=install_weak_deps=False \
        man-db man-pages info vim-enhanced nano less which file findutils procps-ng psmisc diffutils \
        tar gzip bzip2 xz zip unzip acl attr passwd shadow-utils util-linux sudo \
        cronie at rsyslog systemd openssh-server openssh-clients rsync \
        iproute iputils bind-utils nftables iptables-nft firewalld chrony NetworkManager \
        parted gdisk lvm2 xfsprogs e2fsprogs dosfstools \
        python3 createrepo_c dnf-plugins-core policycoreutils \
    && (dnf -y install star || echo "star non disponibile") \
    && mkdir -p /srv/repo \
    && dnf download --destdir /srv/repo tree \
    && createrepo_c -q /srv/repo \
    && printf '[locale]\nname=Repository locale\nbaseurl=file:///srv/repo\nenabled=0\ngpgcheck=0\n' \
        > /etc/yum.repos.d/locale.repo \
    && dnf clean all \
    && mandb -q \
    && useradd --create-home app

CMD ["sleep", "infinity"]
