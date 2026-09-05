"""Synthesizable BAR backend: byte-enabled PIO RAM and CRC-32/ISO-HDLC.

This is not a PCIe endpoint. An endpoint adapter must translate BAR transactions
to the single-outstanding request/response interface documented in README.md.
"""
from amaranth import Cat, Const, Elaboratable, Module, Mux, ResetSignal, Signal, unsigned
from amaranth.lib.memory import Memory


class Accelerator(Elaboratable):
    def __init__(self):
        self.req_valid = Signal()
        self.req_ready = Signal()
        self.req_write = Signal()
        self.req_addr = Signal(16)
        self.req_wdata = Signal(32)
        self.req_wstrb = Signal(4)
        self.rsp_valid = Signal()
        self.rsp_ready = Signal()
        self.rsp_rdata = Signal(32)

    def ports(self):
        return [self.req_valid, self.req_ready, self.req_write, self.req_addr,
                self.req_wdata, self.req_wstrb, self.rsp_valid, self.rsp_ready,
                self.rsp_rdata]

    def elaborate(self, platform):
        m = Module()
        scratch, length, result, cycles = (Signal(32, name=n) for n in
                                          ('scratch', 'length', 'result', 'cycles'))
        busy, done, error = (Signal(name=n) for n in ('busy', 'done', 'error'))
        crc = Signal(32, init=0xffffffff)
        index = Signal(12)
        count = Signal(13)
        compute = Signal()
        response_reg = Signal(32)
        response_ram = Signal()
        accept, aligned, is_ram, write_reg = (Signal(name=n) for n in
                                            ('accept', 'aligned', 'is_ram', 'write_reg'))
        clear, start = Signal(), Signal()
        m.submodules.ram = ram = Memory(shape=unsigned(32), depth=1024, init=[])
        host_read = ram.read_port()
        engine_read = ram.read_port()
        host_write = ram.write_port(granularity=8)
        byte_mask = Cat(*(Mux(self.req_wstrb[i], Const(0xff, 8), Const(0, 8))
                          for i in range(4)))

        m.d.comb += [
            self.req_ready.eq(~self.rsp_valid & ~ResetSignal()),
            accept.eq(self.req_valid & self.req_ready),
            aligned.eq(self.req_addr[:2] == 0),
            is_ram.eq(self.req_addr[12:] == 1),
            write_reg.eq(accept & self.req_write & aligned),
            clear.eq(write_reg & (self.req_addr == 0x000c) &
                     self.req_wstrb[0] & self.req_wdata[1]),
            start.eq(write_reg & (self.req_addr == 0x000c) &
                     self.req_wstrb[0] & self.req_wdata[0]),
            host_write.addr.eq(self.req_addr[2:12]),
            host_write.data.eq(self.req_wdata),
            host_write.en.eq(Mux(write_reg & is_ram & ~busy,
                                 self.req_wstrb, Const(0, 4))),
            host_read.addr.eq(self.req_addr[2:12]),
            host_read.en.eq(accept & ~self.req_write & aligned & is_ram),
            engine_read.addr.eq(index[2:]),
            engine_read.en.eq(busy & ~compute & ~ResetSignal()),
            self.rsp_rdata.eq(Mux(response_ram, host_read.data, response_reg)),
        ]

        # One accepted request produces one response, stable until consumed.
        with m.If(self.rsp_valid & self.rsp_ready):
            m.d.sync += self.rsp_valid.eq(0)
        with m.If(accept):
            m.d.sync += [self.rsp_valid.eq(1), response_reg.eq(0),
                         response_ram.eq(~self.req_write & aligned & is_ram)]
            with m.If(~self.req_write & aligned & ~is_ram):
                with m.Switch(self.req_addr):
                    for offset, value in [(0x00, 0x58363141), (0x04, 1), (0x08, scratch),
                                          (0x10, Cat(busy, done, error)), (0x14, length),
                                          (0x18, result), (0x1c, cycles)]:
                        with m.Case(offset):
                            m.d.sync += response_reg.eq(value)
            with m.If(self.req_write & aligned):
                with m.Switch(self.req_addr):
                    with m.Case(0x08):
                        m.d.sync += scratch.eq((scratch & ~byte_mask) |
                                               (self.req_wdata & byte_mask))
                    with m.Case(0x14):
                        with m.If(~busy):
                            m.d.sync += length.eq((length & ~byte_mask) |
                                                  (self.req_wdata & byte_mask))

        # The parallel byte update is eight unrolled reflected CRC steps.
        crc_steps = [Signal(32, name=f'crc_step_{i}') for i in range(9)]
        m.d.comb += crc_steps[0].eq(crc ^ engine_read.data.word_select(index[:2], 8))
        for i in range(8):
            m.d.comb += crc_steps[i + 1].eq((crc_steps[i] >> 1) ^
                                           Mux(crc_steps[i][0], 0xedb88320, 0))

        with m.If(clear):
            m.d.sync += [busy.eq(0), done.eq(0), error.eq(0), result.eq(0),
                         cycles.eq(0), compute.eq(0), index.eq(0), count.eq(0),
                         crc.eq(0xffffffff)]
        with m.Elif(start & ~busy):
            m.d.sync += [done.eq(0), error.eq(0), result.eq(0), cycles.eq(0),
                         crc.eq(0xffffffff), index.eq(0), compute.eq(0)]
            with m.If(length > 4096):
                m.d.sync += error.eq(1)
            with m.Elif(length == 0):
                m.d.sync += done.eq(1)
            with m.Else():
                m.d.sync += [busy.eq(1), count.eq(length)]
        with m.Elif(busy):
            with m.If(cycles != 0xffffffff):
                m.d.sync += cycles.eq(cycles + 1)
            with m.If(~compute):
                m.d.sync += compute.eq(1)
            with m.Else():
                m.d.sync += [crc.eq(crc_steps[8]), compute.eq(0)]
                with m.If(index == count - 1):
                    m.d.sync += [result.eq(crc_steps[8] ^ 0xffffffff),
                                 busy.eq(0), done.eq(1)]
                with m.Else():
                    m.d.sync += index.eq(index + 1)
        return m
