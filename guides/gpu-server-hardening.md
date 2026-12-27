# Hardening a self-hosted agent and GPU server

Last verified: 2026-12-27
Checked: the NVLink statements, against NVIDIA's whitepaper and the nvtrust README.
Not re-checked: kernel parameters and BMC advice.

Tools for each layer are in the [security catalogue](../catalogue/security-tools.md).

## Kernel and sandbox

- Landlock, seccomp and AppArmor limit a process, but it still shares the host kernel. Combine them.
- For untrusted code, use a microVM with its own guest kernel, such as Firecracker or CubeSandbox.
- Pair detection (Falco) with enforcement in the kernel (Tetragon). Detection alone arrives after the event.

## Confidential computing

Pair AMD SEV-SNP or Intel TDX with [NVIDIA Confidential Computing](https://docs.nvidia.com/confidential-computing/). Verify remote attestation, for example with [nvtrust](https://github.com/NVIDIA/nvtrust), **before** you release model weights or secrets into the VM.

| Multi-GPU mode | CPU to GPU | GPU to GPU over NVLink |
|---|---|---|
| Hopper, Protected PCIe | Encrypted | **Not encrypted** |
| Blackwell | Encrypted | Encrypted |

Source: [NVIDIA whitepaper](https://docs.nvidia.com/nvidia-secure-ai-with-blackwell-and-hopper-gpus-whitepaper.pdf), multi-GPU pass-through sections.

## BMC and IPMI

- Put BMCs on a separate, firewalled management VLAN without internet access.
- Disable IPMI v1.5 and cipher 0. Use Redfish over TLS.
- Keep the BMC firmware patched.

## IOMMU and PCIe

Limit direct memory access between devices ([kernel parameters](https://docs.kernel.org/admin-guide/kernel-parameters.html)):

- Set `iommu.passthrough=0 iommu.strict=1`, plus `intel_iommu=on` (Intel VT-d) or `amd_iommu=force_isolation` (AMD-Vi).
- Check PCIe Access Control Services with `lspci -vvv | grep -i "Access Control"`.
- Check the groups in `/sys/kernel/iommu_groups/`.

These settings can affect performance and device support. Test them on a machine that you can reach out of band.

Firmware and hardware-lab tools are [parked](../catalogue/parked.md).
