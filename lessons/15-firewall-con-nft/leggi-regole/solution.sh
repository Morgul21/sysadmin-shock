nft list chain inet filter input | grep -oE 'dport (5432|8443|9100) accept' | cut -d' ' -f2
