module transfer_12 (
  input wire clk,
  input wire rst,
  input wire push,
  input wire pop,
  input wire flush,
  input wire [7:0] data_in,
  output wire [7:0] data_out,
  output wire valid_out,
  output wire empty,
  output wire full,
  output wire almost_full,
  output wire overrun,
  output wire [1:0] count,
  output wire [7:0] delivered_count
);
  localparam [1:0] COUNT_ZERO = 2'd0;
  localparam [1:0] COUNT_ONE = 2'd1;
  localparam [1:0] COUNT_TWO = 2'd2;
  localparam [7:0] DELIVERED_MAX = 8'd255;

  reg [7:0] entry0;
  reg [7:0] entry1;
  reg [1:0] count_reg;
  reg overrun_reg;
  reg [7:0] delivered_reg;

  reg [7:0] data_out_next;
  reg valid_out_next;
  reg [1:0] count_next;
  reg overrun_next;
  reg [7:0] delivered_next;
  reg [7:0] entry0_next;
  reg [7:0] entry1_next;

  assign data_out = data_out_next;
  assign valid_out = valid_out_next;
  assign empty = (count_reg == COUNT_ZERO);
  assign full = (count_reg == COUNT_TWO);
  assign almost_full = (count_reg == COUNT_ONE);
  assign overrun = overrun_reg;
  assign count = count_reg;
  assign delivered_count = delivered_reg;

  always @* begin
    data_out_next = 8'd0;
    valid_out_next = 1'b0;
    count_next = count_reg;
    overrun_next = overrun_reg;
    delivered_next = delivered_reg;
    entry0_next = entry0;
    entry1_next = entry1;

    if (flush) begin
      count_next = COUNT_ZERO;
      data_out_next = 8'd0;
      valid_out_next = 1'b0;
      entry0_next = 8'd0;
      entry1_next = 8'd0;
    end else begin
      if (pop && (count_reg != COUNT_ZERO)) begin
        data_out_next = entry0;
        valid_out_next = 1'b1;
        if (delivered_reg != DELIVERED_MAX) begin
          delivered_next = delivered_reg + 8'd1;
        end
        if (count_reg == COUNT_TWO) begin
          entry0_next = entry1;
          entry1_next = 8'd0;
          count_next = COUNT_ONE;
        end else begin
          entry0_next = 8'd0;
          entry1_next = 8'd0;
          count_next = COUNT_ZERO;
        end
      end else if (push && (count_reg == COUNT_ZERO)) begin
        data_out_next = data_in;
        valid_out_next = 1'b1;
        entry0_next = 8'd0;
        entry1_next = 8'd0;
        count_next = COUNT_ZERO;
      end else if (push && (count_reg == COUNT_ONE)) begin
        entry1_next = data_in;
        count_next = COUNT_TWO;
      end else if (push && (count_reg == COUNT_TWO)) begin
        overrun_next = 1'b1;
      end
    end
  end

  always @(posedge clk) begin
    if (rst) begin
      entry0 <= 8'd0;
      entry1 <= 8'd0;
      count_reg <= COUNT_ZERO;
      overrun_reg <= 1'b0;
      delivered_reg <= 8'd0;
    end else begin
      entry0 <= entry0_next;
      entry1 <= entry1_next;
      count_reg <= count_next;
      overrun_reg <= overrun_next;
      delivered_reg <= delivered_next;
    end
  end
endmodule
