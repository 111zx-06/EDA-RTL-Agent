module transfer_09 (
  input wire [7:0] cmd,
  input wire [6:0] segment_invert,
  input wire blink_en,
  input wire blank_en,
  input wire decimal_point,
  input wire [1:0] blink_phase,
  input wire activity_clear,
  output reg [6:0] seg_out,
  output reg dp_out,
  output reg unsupported,
  output reg display_active,
  output reg [3:0] decoded_symbol,
  output reg [2:0] command_class,
  output reg blink_applied,
  output reg blank_applied,
  output reg invert_applied,
  output reg [6:0] raw_pattern
);
  always @* begin
    raw_pattern = 7'b0000000;
    decoded_symbol = 4'b0000;
    command_class = 3'b000;
    unsupported = 1'b0;
    blink_applied = 1'b0;
    blank_applied = 1'b0;
    invert_applied = 1'b0;
    seg_out = 7'b0000000;
    dp_out = 1'b0;
    display_active = 1'b0;

    if (cmd[7:6] == 2'b00) begin
      command_class = 3'b001;
      decoded_symbol = cmd[3:0];
      if (cmd[3:0] == 4'b0000) begin
        raw_pattern = 7'b1111110;
      end else if (cmd[3:0] == 4'b0001) begin
        raw_pattern = 7'b0110000;
      end else if (cmd[3:0] == 4'b0010) begin
        raw_pattern = 7'b1101101;
      end else if (cmd[3:0] == 4'b0011) begin
        raw_pattern = 7'b1111001;
      end else if (cmd[3:0] == 4'b0100) begin
        raw_pattern = 7'b0110011;
      end else if (cmd[3:0] == 4'b0101) begin
        raw_pattern = 7'b1011011;
      end else if (cmd[3:0] == 4'b0110) begin
        raw_pattern = 7'b1011111;
      end else if (cmd[3:0] == 4'b0111) begin
        raw_pattern = 7'b1110000;
      end else if (cmd[3:0] == 4'b1000) begin
        raw_pattern = 7'b1111111;
      end else if (cmd[3:0] == 4'b1001) begin
        raw_pattern = 7'b1111011;
      end else if (cmd[3:0] == 4'b1010) begin
        raw_pattern = 7'b1110111;
      end else if (cmd[3:0] == 4'b1011) begin
        raw_pattern = 7'b0011111;
      end else if (cmd[3:0] == 4'b1100) begin
        raw_pattern = 7'b1001110;
      end else if (cmd[3:0] == 4'b1101) begin
        raw_pattern = 7'b0111101;
      end else if (cmd[3:0] == 4'b1110) begin
        raw_pattern = 7'b1001111;
      end else begin
        raw_pattern = 7'b1000111;
      end
    end else if (cmd[7:6] == 2'b01) begin
      command_class = 3'b010;
      decoded_symbol = cmd[3:0];
      if (cmd[3:0] == 4'b0000) begin
        raw_pattern = 7'b0000001;
      end else if (cmd[3:0] == 4'b0001) begin
        raw_pattern = 7'b0001000;
      end else if (cmd[3:0] == 4'b0010) begin
        raw_pattern = 7'b0100001;
      end else if (cmd[3:0] == 4'b0011) begin
        raw_pattern = 7'b0000110;
      end else if (cmd[3:0] == 4'b0100) begin
        raw_pattern = 7'b0011001;
      end else if (cmd[3:0] == 4'b0101) begin
        raw_pattern = 7'b0010010;
      end else if (cmd[3:0] == 4'b0110) begin
        raw_pattern = 7'b0000010;
      end else if (cmd[3:0] == 4'b0111) begin
        raw_pattern = 7'b1111000;
      end else if (cmd[3:0] == 4'b1000) begin
        raw_pattern = 7'b0000000;
      end else if (cmd[3:0] == 4'b1001) begin
        raw_pattern = 7'b0010000;
      end else if (cmd[3:0] == 4'b1010) begin
        raw_pattern = 7'b0001001;
      end else if (cmd[3:0] == 4'b1011) begin
        raw_pattern = 7'b0000011;
      end else if (cmd[3:0] == 4'b1100) begin
        raw_pattern = 7'b1000110;
      end else if (cmd[3:0] == 4'b1101) begin
        raw_pattern = 7'b0100001;
      end else if (cmd[3:0] == 4'b1110) begin
        raw_pattern = 7'b0000111;
      end else begin
        raw_pattern = 7'b0001110;
      end
    end else if (cmd[7:6] == 2'b10) begin
      command_class = 3'b011;
      decoded_symbol = cmd[3:0];
      if (cmd[3:0] == 4'b0000) begin
        raw_pattern = 7'b0000000;
      end else if (cmd[3:0] == 4'b0001) begin
        raw_pattern = 7'b0000001;
      end else if (cmd[3:0] == 4'b0010) begin
        raw_pattern = 7'b0000010;
      end else if (cmd[3:0] == 4'b0011) begin
        raw_pattern = 7'b0000100;
      end else if (cmd[3:0] == 4'b0100) begin
        raw_pattern = 7'b0001000;
      end else if (cmd[3:0] == 4'b0101) begin
        raw_pattern = 7'b0010000;
      end else if (cmd[3:0] == 4'b0110) begin
        raw_pattern = 7'b0100000;
      end else if (cmd[3:0] == 4'b0111) begin
        raw_pattern = 7'b1000000;
      end else if (cmd[3:0] == 4'b1000) begin
        raw_pattern = 7'b0000000;
      end else if (cmd[3:0] == 4'b1001) begin
        raw_pattern = 7'b0000000;
      end else if (cmd[3:0] == 4'b1010) begin
        raw_pattern = 7'b0000000;
      end else if (cmd[3:0] == 4'b1011) begin
        raw_pattern = 7'b0000000;
      end else if (cmd[3:0] == 4'b1100) begin
        raw_pattern = 7'b0000000;
      end else if (cmd[3:0] == 4'b1101) begin
        raw_pattern = 7'b0000000;
      end else if (cmd[3:0] == 4'b1110) begin
        raw_pattern = 7'b0000000;
      end else begin
        raw_pattern = 7'b0000000;
      end
    end else begin
      command_class = 3'b100;
      decoded_symbol = 4'b0000;
      raw_pattern = 7'b0000000;
      unsupported = 1'b1;
    end

    if (blink_en && (blink_phase == 2'b00)) begin
      blink_applied = 1'b1;
      raw_pattern = 7'b0000000;
    end

    if (blank_en) begin
      blank_applied = 1'b1;
      raw_pattern = 7'b0000000;
    end

    if (segment_invert != 7'b0000000) begin
      invert_applied = 1'b1;
      seg_out = raw_pattern ^ segment_invert;
    end else begin
      seg_out = raw_pattern;
    end

    if (blank_en) begin
      dp_out = 1'b0;
    end else if (blink_en && (blink_phase == 2'b00)) begin
      dp_out = 1'b0;
    end else begin
      dp_out = decimal_point;
    end

    if (activity_clear) begin
      display_active = 1'b0;
    end else if (blank_en) begin
      display_active = 1'b0;
    end else if (blink_en && (blink_phase == 2'b00)) begin
      display_active = 1'b0;
    end else if (seg_out != 7'b0000000) begin
      display_active = 1'b1;
    end else if (dp_out) begin
      display_active = 1'b1;
    end else begin
      display_active = 1'b0;
    end
  end
endmodule
