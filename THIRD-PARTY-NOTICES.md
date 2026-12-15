# Third-party software used by CyberLab integrations

This document records upstream attribution and license references. It does not
replace upstream licenses or assign one license to the complete CyberLab project
or to every component of a SONiC VM image.

## Android / Bliss OS disk preparation

The Android installer downloads the pinned Bliss OS 16.9.7 FOSS ISO separately
from the [upstream distribution](https://sourceforge.net/projects/blissos-x86/).
The image includes Android/AOSP, Linux and other separately licensed components;
its complete image must not be assigned a single blanket license. Vendor ISO,
system image and notice files are preserved in the generated Android directory.

CyberLab modifies the **plaintext init script inside the generated initrd** to
bind its bootstrap init fragment and require ADB authentication during early
boot. The original notices in that script remain intact. The modified script
is available as source inside the generated initrd (gzip + CPIO); the patch and
reproducible builder are in `INSTALLFILES/ANDROID01/disk_image.py`, and the added
guest script is `INSTALLFILES/ANDROID01/guest_boot.sh`. The upstream installer
source is [BlissRoms-x86/bootable_newinstaller](https://github.com/BlissRoms-x86/bootable_newinstaller).
These integration changes are identified in the generated recipe manifest.

The UEFI fallback loader is generated with the node's packaged GNU GRUB tools.
Retain the applicable GRUB, Linux, Android and other component licenses and meet
corresponding-source/source-offer obligations when redistributing a prepared
disk or VM export. The Git repository distributes integration code; it does not
include the vendor ISO, generated OS disks or node credentials. The ordinary
Proxmox `qm vncproxy` command supplies the console transport without embedding
Proxmox source/binaries or distributing Proxmox credentials to students.

## SONiC

CyberLab integrates **SONiC VS**, the virtual-switch platform of the open-source
SONiC network operating system. Credit belongs to the SONiC community and the
respective upstream contributors and copyright holders.

- Project: https://sonic-net.github.io/SONiC/
- Build source: https://github.com/sonic-net/sonic-buildimage
- Upstream buildimage license: https://github.com/sonic-net/sonic-buildimage/blob/master/LICENSE
- Apache License 2.0 terms: https://www.apache.org/licenses/LICENSE-2.0

The upstream buildimage LICENSE identifies Apache License 2.0 and carries a
Microsoft copyright notice. Apache 2.0 permits use, modification and distribution
subject to its terms, including use in an educational lab. It provides no
warranty and does not grant general trademark rights.

The installer currently selects Azure VS build **1293322**, branch **202605**,
revision **5febf156d1251b717ffe5add13f9fd37ed045151**. This identifies the installed
build; the upstream license link above refers to the current source repository,
not an audit of every package in that binary image. The installer downloads the
image separately; the image itself is not included in this Git repository.

The SONiC image also contains Linux, Debian packages, containers and other
components governed by their own licenses. The buildimage Apache license must
not be treated as the license of the whole image. Retain the notices and license
information supplied with the exact image and its components, including package
copyright information such as `/usr/share/doc/<package>/copyright` where present.

When redistributing an image, a modified image, a VM export or a derivative:

- Include the applicable license texts and retain required copyright and
  attribution notices.
- For Apache-licensed material, identify modified files and carry forward
  applicable upstream NOTICE attributions when supplied.
- Meet the separate obligations of included copyleft software, including
  corresponding source or a valid source offer where required by that license.
  A README attribution or link alone does not satisfy those obligations.
- Preserve the notices for the exact versions being redistributed; do not assume
  that distributing only the CyberLab installer and distributing a VM image
  impose identical requirements.

CyberLab's serial bootstrap, VLAN configuration, fixed virtual cabling and
capture controls are its integration layer. SONiC project names and product
names identify the upstream software; they do not imply sponsorship or
endorsement by SONiC, Microsoft or other contributors.

## Wireshark and its container

- Wireshark: https://www.wireshark.org/
- Wireshark license information: https://github.com/wireshark/wireshark/blob/master/README.md#license
- LinuxServer.io container source: https://github.com/linuxserver/docker-wireshark
- Container documentation: https://docs.linuxserver.io/images/docker-wireshark/

Wireshark is distributed under the GNU GPL version 2 or later. The LinuxServer.io
packaging and other software in its image have their own applicable notices and
license terms. CyberLab downloads the container image separately and pins its
identity in `INSTALLFILES/GUACVM/capture/image.json`. Preserve component notices
and meet their license obligations if redistributing the container or VM image.

For deployment and operation, see the [SONiC guide](INSTALLFILES/SONIC/README.md)
and [Packet Capture guide](INSTALLFILES/CAPTURE/README.md).
## Exercises portal libraries

The portal locally serves Marked 18.4.0 and DOMPurify 3.5.1. Exact download URLs,
checksums and upstream license files are in
[the vendored library folder](INSTALLFILES/GUACVM/nginx/web/vendor/README.md).
Retain library headers and accompanying license texts when distributing GuacVM.

## OT exercise applications

The OT Compose files reference upstream container images by digest. They do not
vendor these applications' source or images into this repository. OpenPLC runtime
is [GPLv3](https://github.com/Autonomy-Logic/openplc-runtime/blob/main/LICENSE);
FUXA is [MIT](https://github.com/frangoteam/FUXA/blob/master/LICENSE).
See the upstream license/notice files for
[Node-RED](https://github.com/node-red/node-red),
[Eclipse Mosquitto](https://github.com/eclipse-mosquitto/mosquitto),
[Eclipse Paho Python](https://github.com/eclipse-paho/paho.mqtt.python), and
[Python](https://www.python.org/psf/license/), including their container base
components. Retain applicable notices; review source/redistribution obligations
before distributing built images. CyberLab does not imply upstream endorsement.
