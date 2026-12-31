# Linux guest provisioning

The tracked `vm/nuxel-vm-bootstrap.sh` and `vm/deploy-vm.sh` are historical Nuxel guest provisioning scripts. They mutate the guest and must be reviewed before use. The Lima cloud-config files observed on the Mac contain an SSH public key and are intentionally not copied; generate a fresh key and substitute it at provisioning time. Install the packages required by the selected Nuxel branch from the guest's package manager, then run the existing verification scripts only against a newly created VM.
