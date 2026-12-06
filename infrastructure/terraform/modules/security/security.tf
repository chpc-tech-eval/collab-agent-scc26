locals {
  host_names = ["edge-01", "api-lb-01", "k8s-cp-01", "k8s-worker-01", "k8s-worker-02"]

  internal_cidrs = {
    mgmt = var.mgmt_cidr
    k8s  = var.k8s_cidr
  }

  # One rule per (host, internal CIDR): allow all traffic from either private network.
  # nftables tightens this in later weeks.
  internal_rules = {
    for pair in setproduct(local.host_names, keys(local.internal_cidrs)) :
    "${pair[0]}-from-${pair[1]}" => {
      host = pair[0]
      cidr = local.internal_cidrs[pair[1]]
    }
  }
}

# One security group per host. Neutron adds allow-all egress rules automatically.
resource "openstack_networking_secgroup_v2" "this" {
  for_each             = toset(local.host_names)
  name                 = "${var.team_name}-${each.key}-sg"
  description          = "Security group for ${each.key}"
  delete_default_rules = false
}

resource "openstack_networking_secgroup_rule_v2" "internal" {
  for_each          = local.internal_rules
  security_group_id = openstack_networking_secgroup_v2.this[each.value.host].id
  direction         = "ingress"
  ethertype         = "IPv4"
  remote_ip_prefix  = each.value.cidr
  # protocol omitted = any protocol
}



# WireGuard: edge-01 only, same source restriction as bootstrap SSH.
resource "openstack_networking_secgroup_rule_v2" "edge_wireguard" {
  security_group_id = openstack_networking_secgroup_v2.this["edge-01"].id
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "udp"
  port_range_min    = 51820
  port_range_max    = 51820
  remote_ip_prefix  = var.admin_ssh_cidr
}

# Allows VPN via Wireguard subnet
# edge-01 is excluded: VPN traffic reaches it decrypted on wg0, after the cloud firewall.
resource "openstack_networking_secgroup_rule_v2" "vpn_ssh" {
  for_each          = toset([for h in local.host_names : h if h != "edge-01"])
  security_group_id = openstack_networking_secgroup_v2.this[each.key].id
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = 22
  port_range_max    = 22
  remote_ip_prefix  = var.vpn_cidr
}

# Allows the API Load Balancer to reach Traefik NodePorts on Kubernetes workers.
resource "openstack_networking_secgroup_rule_v2" "vpn_ingress" {
  for_each = {
    "worker-01-http"  = { host = "k8s-worker-01", port = 30080 }
    "worker-01-https" = { host = "k8s-worker-01", port = 30443 }
    "worker-02-http"  = { host = "k8s-worker-02", port = 30080 }
    "worker-02-https" = { host = "k8s-worker-02", port = 30443 }
  }

  security_group_id = openstack_networking_secgroup_v2.this[each.value.host].id
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = each.value.port
  port_range_max    = each.value.port
  remote_ip_prefix  = "172.26.1.10/32"
}

# Allows VPN clients to reach HTTP on api-lb-01.
# Allows VPN clients to reach HTTPS on api-lb-01.
# Does not open these ports on the Kubernetes workers or other servers.
# Does not change the existing SSH or Kubernetes API rules.
resource "openstack_networking_secgroup_rule_v2" "api_lb_http" {
  security_group_id = openstack_networking_secgroup_v2.this["api-lb-01"].id
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = 80
  port_range_max    = 80
  remote_ip_prefix  = var.vpn_cidr
}

resource "openstack_networking_secgroup_rule_v2" "api_lb_https" {
  security_group_id = openstack_networking_secgroup_v2.this["api-lb-01"].id
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = 443
  port_range_max    = 443
  remote_ip_prefix  = var.vpn_cidr
}
