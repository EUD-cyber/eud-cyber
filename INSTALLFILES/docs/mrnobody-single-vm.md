# MrNobody Single VM-installation

Vælg **Single VM → MrNobody → Big eller Mini** og indtast labnummeret.
Installeren kontrollerer labbets bridges og storage, samt om der allerede findes
et MrNobody i labbet. Det samme MrNobody-installationsscript bruges, når du
vælger MrNobody som tilvalg i Big/Mini.

VM'en får labbets LAN1, LAN2 og OOBM. Efter første opstart opretter installerens
normale arbejdsgang `First_snapshot` og starter VM'en igen. Åbn GUI'en via labbets
MrNobody-forbindelse, eller brug `mrnobody status` og `mrnobody phases` i CLI'en.
Du kan opdatere installationen med `sudo mrnobody update`.

Master/Slave og agenttjenesterne er udfaset. Det lokale webinterface, faserne,
scenarierne og rapporterne bruges på den almindelige MrNobody-VM.
