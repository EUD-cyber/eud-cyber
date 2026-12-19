# MrNobody Single VM-installation

Vælg **Single VM → MrNobody → Big eller Mini** og indtast labnummeret.
Installeren kontrollerer labbets bridges og storage, samt om der allerede findes
et MrNobody i labbet. Det samme MrNobody-installationsscript bruges, når du
vælger MrNobody som tilvalg i Big/Mini.

VM'en får labbets LAN1, LAN2 og OOBM. Når labbet har LAN3/OT, får MrNobody også
`192.168.3.254/24` på `net3`. LAN1 beholder default gateway `192.168.1.1`.
Med SONiC bruger `net3` den reserverede Ethernet76/VLAN300-port. Med OVS bruges
labbets eksisterende LAN3-bridge.

Efter første opstart opretter installeren `First_snapshot` og starter VM'en
igen. Åbn GUI'en via labbets
MrNobody-forbindelse, eller brug `mrnobody status` og `mrnobody phases` i CLI'en.
Du kan opdatere installationen med `sudo mrnobody update`.

Master/Slave og agenttjenesterne er udfaset. Det lokale webinterface, faserne,
scenarierne og rapporterne bruges på den almindelige MrNobody-VM.
