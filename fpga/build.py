"""Export portable Verilog and RTLIL; does not build a PCIe bitstream."""
from pathlib import Path
from amaranth.back import rtlil, verilog
from fpga.accel import Accelerator


def main():
    out = Path(__file__).resolve().parents[1] / 'build' / 'fpga'
    out.mkdir(parents=True, exist_ok=True)
    dut = Accelerator()
    (out / 'x61_accel.v').write_text(verilog.convert(dut, name='x61_accel', ports=dut.ports()),
                                    encoding='utf-8', newline='\n')
    dut = Accelerator()
    (out / 'x61_accel.il').write_text(rtlil.convert(dut, name='x61_accel', ports=dut.ports()),
                                     encoding='utf-8', newline='\n')
    print(f'Exported Verilog and RTLIL to {out}; PCIe PHY/endpoint adapter not included.')


if __name__ == '__main__':
    main()
