# Testes do protocolo no PC (sem AVR, sem cartucho): framing, CRC32, sessão (modo MOCK e modo fluxo).
# Usa os arquivos do próprio fork (../src/dumper), os mesmos que vão para o Mega.
CXX ?= g++
CXXFLAGS ?= -std=c++11 -Wall -Wextra -O1
SRC = ../src/dumper/oscr_proto.cpp ../src/dumper/oscr_session.cpp
HDR = ../src/dumper/oscr_proto.h ../src/dumper/oscr_session.h

test: build/test_proto build/test_snes_plan build/test_mdflash build/test_sms build/test_n64 build/test_snes_type build/test_nes build/test_gba369 build/test_snesacc build/test_mdextra build/test_mdbank build/test_gbacc build/test_gbprobe build/test_colv build/test_ngp build/test_vec build/test_arc build/test_rca build/test_pyu build/test_sv build/test_pv build/test_bally build/test_chf build/test_ody build/test_pkm build/test_vsm build/test_msx build/test_trs build/test_gbs build/test_gbmem build/test_vic20 build/test_c64 build/test_lj build/test_ljpro build/test_ti99 build/test_loopy build/test_acan build/test_leap build/test_cps3 build/test_vb build/test_intv build/test_pce build/test_ws build/test_pcw build/test_a26
	./build/test_nes
	./build/test_gba369
	./build/test_snesacc
	./build/test_mdextra
	./build/test_mdbank
	./build/test_gbacc
	./build/test_gbprobe
	./build/test_snes_type
	./build/test_sms
	./build/test_colv
	./build/test_ngp
	./build/test_vec
	./build/test_arc
	./build/test_rca
	./build/test_pyu
	./build/test_sv
	./build/test_pv
	./build/test_bally
	./build/test_chf
	./build/test_ody
	./build/test_pkm
	./build/test_vsm
	./build/test_msx
	./build/test_trs
	./build/test_vic20
	./build/test_c64
	./build/test_lj
	./build/test_ljpro
	./build/test_ti99
	./build/test_loopy
	./build/test_acan
	./build/test_leap
	./build/test_cps3
	./build/test_vb
	./build/test_intv
	./build/test_pce
	./build/test_ws
	./build/test_pcw
	./build/test_gbs
	./build/test_gbmem
	./build/test_a26
	./build/test_n64
	./build/test_proto
	./build/test_snes_plan
	./build/test_mdflash

build/test_sms: test_sms.cpp ../include/dumper/SmsCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_sms.cpp

build/test_colv: test_colv.cpp ../include/dumper/ColvCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_colv.cpp

build/test_ngp: test_ngp.cpp ../include/dumper/NgpCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_ngp.cpp

build/test_vec: test_vec.cpp ../include/dumper/VecCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_vec.cpp

build/test_arc: test_arc.cpp ../include/dumper/ArcCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_arc.cpp

build/test_rca: test_rca.cpp ../include/dumper/RcaCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_rca.cpp

build/test_pyu: test_pyu.cpp ../include/dumper/PyuCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_pyu.cpp

build/test_sv: test_sv.cpp ../include/dumper/SvCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_sv.cpp

build/test_pv: test_pv.cpp ../include/dumper/PvCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_pv.cpp

build/test_bally: test_bally.cpp ../include/dumper/BallyCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_bally.cpp

build/test_chf: test_chf.cpp ../include/dumper/ChfCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_chf.cpp

build/test_ody: test_ody.cpp ../include/dumper/OdyCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_ody.cpp

build/test_pkm: test_pkm.cpp ../include/dumper/PkmCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_pkm.cpp

build/test_vsm: test_vsm.cpp ../include/dumper/VsmCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_vsm.cpp

build/test_msx: test_msx.cpp ../include/dumper/MsxCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_msx.cpp

build/test_trs: test_trs.cpp ../include/dumper/TrsCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_trs.cpp

build/test_gbs: test_gbs.cpp ../include/dumper/GbSmartCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_gbs.cpp

build/test_gbmem: test_gbmem.cpp ../include/dumper/GbMemCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_gbmem.cpp

build/test_vic20: test_vic20.cpp ../include/dumper/Vic20Core.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_vic20.cpp

build/test_c64: test_c64.cpp ../include/dumper/C64Core.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_c64.cpp

build/test_lj: test_lj.cpp ../include/dumper/LjCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_lj.cpp

build/test_vb: test_vb.cpp ../include/dumper/VbCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_vb.cpp

build/test_intv: test_intv.cpp ../include/dumper/IntvCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_intv.cpp

build/test_pce: test_pce.cpp ../include/dumper/PceCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_pce.cpp

build/test_ws: test_ws.cpp ../include/dumper/WsCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_ws.cpp

build/test_pcw: test_pcw.cpp ../include/dumper/PcwCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_pcw.cpp

build/test_ljpro: test_ljpro.cpp ../include/dumper/LjProCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_ljpro.cpp

build/test_ti99: test_ti99.cpp ../include/dumper/TiCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_ti99.cpp

build/test_loopy: test_loopy.cpp ../include/dumper/LoopyCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_loopy.cpp

build/test_acan: test_acan.cpp ../include/dumper/AcanCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_acan.cpp

build/test_leap: test_leap.cpp ../include/dumper/LeapCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_leap.cpp

build/test_cps3: test_cps3.cpp ../include/dumper/Cps3Core.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_cps3.cpp

build/test_a26: test_a26.cpp ../include/dumper/AtariCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_a26.cpp

build/test_snes_type: test_snes_type.cpp ../include/dumper/SnesType.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_snes_type.cpp

build/test_nes: test_nes.cpp ../include/dumper/NesCore.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_nes.cpp

build/test_gba369: test_gba369.cpp ../include/dumper/Gba369.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_gba369.cpp

build/test_snesacc: test_snesacc.cpp ../include/dumper/SnesAcc.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_snesacc.cpp

build/test_gbprobe: test_gbprobe.cpp ../include/dumper/GbProbe.h
	@mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_gbprobe.cpp

build/test_gbacc: test_gbacc.cpp ../include/dumper/GbAcc.h ../include/dumper/GbRtc.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_gbacc.cpp

build/test_mdextra: test_mdextra.cpp ../include/dumper/MdExtra.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_mdextra.cpp

build/test_mdbank: test_mdbank.cpp ../include/dumper/MdBank.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_mdbank.cpp

build/test_n64: test_n64.cpp ../include/dumper/N64Core.h
	mkdir -p build
	$(CXX) -std=c++11 -Wall -Wextra -O1 -o $@ test_n64.cpp

build/test_mdflash: test_mdflash.cpp md_chip_model.h ../include/dumper/MdFlashCore.h
	mkdir -p build
	$(CXX) -std=c++17 -Wall -Wextra -O1 -o $@ test_mdflash.cpp

build/test_snes_plan: test_snes_plan.cpp ../include/dumper/SnesPlan.h
	mkdir -p build
	$(CXX) -std=c++17 -Wall -Wextra -O1 -o $@ test_snes_plan.cpp

build/test_proto: test_proto.cpp $(SRC) $(HDR)
	mkdir -p build
	$(CXX) $(CXXFLAGS) -o $@ test_proto.cpp $(SRC)

build/sim_stdio: sim_stdio.cpp $(SRC) $(HDR)
	mkdir -p build
	$(CXX) $(CXXFLAGS) -o $@ sim_stdio.cpp $(SRC)

clean:
	rm -rf build
