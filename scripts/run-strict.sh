#!/bin/bash
cd /home/monster/pissarro-port-lab/work
cp /home/monster/pissarro-port-lab/stock-board-audit/selinux-tornado-pissarro/pissarro-extra.strict.cil /home/monster/pissarro-port-lab/stock-board-audit/selinux-tornado-pissarro/pissarro-extra.cil
bash build-secilc-qemu.sh > build-secilc-qemu.out 2>&1
echo "secilc: $(grep -a \"SECILC-STATUS\|LOAD-RESULT\" secilc-qemu.log | tr \"\n\" \" \") size=$(stat -c %s sepolicy.android)" > strict.status
if grep -aq "SECILC-STATUS 0" secilc-qemu.log; then bash build-stage-init.sh 420 > build-stage-init.out 2>&1; echo STAGE-DONE >> strict.status; else echo SECILC-FAILED >> strict.status; fi
cp /home/monster/pissarro-port-lab/stock-board-audit/selinux-tornado-pissarro/pissarro-extra.cil.keep /home/monster/pissarro-port-lab/stock-board-audit/selinux-tornado-pissarro/pissarro-extra.cil
cp qemu-stage.log qemu-stage-strict.log
echo RESTORED-DONE >> strict.status
