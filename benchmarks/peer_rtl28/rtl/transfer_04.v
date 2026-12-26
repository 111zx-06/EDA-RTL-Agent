module transfer_04 (
  input wire [9:0] alarm_vec,
  input wire [9:0] alarm_mask,
  input wire priority_high,
  output wire [9:0] masked_alarms,
  output wire [3:0] lowest_pos,
  output wire [3:0] highest_pos,
  output wire [3:0] priority_pos,
  output wire priority_valid,
  output wire [3:0] active_count,
  output wire any_active,
  output wire all_in_zone_a,
  output wire all_in_zone_b,
  output wire all_in_one_zone
);

  localparam [3:0] POS_NONE = 4'd15;
  localparam [3:0] COUNT_ZERO = 4'd0;
  localparam [9:0] ZONE_A_MASK = 10'b0000001111;
  localparam [9:0] ZONE_B_MASK = 10'b1111110000;

  reg [3:0] lowest_r;
  reg [3:0] highest_r;
  reg [3:0] priority_r;
  reg [3:0] count_r;
  reg any_r;
  reg zone_a_r;
  reg zone_b_r;
  reg zone_one_r;

  assign masked_alarms = alarm_vec & alarm_mask;

  always @* begin
    lowest_r = POS_NONE;
    highest_r = POS_NONE;
    priority_r = POS_NONE;
    count_r = COUNT_ZERO;
    any_r = 1'b0;
    zone_a_r = 1'b0;
    zone_b_r = 1'b0;
    zone_one_r = 1'b0;

    if (masked_alarms[0]) begin
      lowest_r = 4'd0;
      count_r = count_r + 4'd1;
      any_r = 1'b1;
    end
    if (masked_alarms[1]) begin
      if (lowest_r == POS_NONE) lowest_r = 4'd1;
      count_r = count_r + 4'd1;
      any_r = 1'b1;
    end
    if (masked_alarms[2]) begin
      if (lowest_r == POS_NONE) lowest_r = 4'd2;
      count_r = count_r + 4'd1;
      any_r = 1'b1;
    end
    if (masked_alarms[3]) begin
      if (lowest_r == POS_NONE) lowest_r = 4'd3;
      count_r = count_r + 4'd1;
      any_r = 1'b1;
    end
    if (masked_alarms[4]) begin
      if (lowest_r == POS_NONE) lowest_r = 4'd4;
      count_r = count_r + 4'd1;
      any_r = 1'b1;
    end
    if (masked_alarms[5]) begin
      if (lowest_r == POS_NONE) lowest_r = 4'd5;
      count_r = count_r + 4'd1;
      any_r = 1'b1;
    end
    if (masked_alarms[6]) begin
      if (lowest_r == POS_NONE) lowest_r = 4'd6;
      count_r = count_r + 4'd1;
      any_r = 1'b1;
    end
    if (masked_alarms[7]) begin
      if (lowest_r == POS_NONE) lowest_r = 4'd7;
      count_r = count_r + 4'd1;
      any_r = 1'b1;
    end
    if (masked_alarms[8]) begin
      if (lowest_r == POS_NONE) lowest_r = 4'd8;
      count_r = count_r + 4'd1;
      any_r = 1'b1;
    end
    if (masked_alarms[9]) begin
      if (lowest_r == POS_NONE) lowest_r = 4'd9;
      count_r = count_r + 4'd1;
      any_r = 1'b1;
    end

    if (masked_alarms[9]) highest_r = 4'd9;
    else if (masked_alarms[8]) highest_r = 4'd8;
    else if (masked_alarms[7]) highest_r = 4'd7;
    else if (masked_alarms[6]) highest_r = 4'd6;
    else if (masked_alarms[5]) highest_r = 4'd5;
    else if (masked_alarms[4]) highest_r = 4'd4;
    else if (masked_alarms[3]) highest_r = 4'd3;
    else if (masked_alarms[2]) highest_r = 4'd2;
    else if (masked_alarms[1]) highest_r = 4'd1;
    else if (masked_alarms[0]) highest_r = 4'd0;

    if (priority_high) begin
      if (masked_alarms[9]) priority_r = 4'd9;
      else if (masked_alarms[8]) priority_r = 4'd8;
      else if (masked_alarms[7]) priority_r = 4'd7;
      else if (masked_alarms[6]) priority_r = 4'd6;
      else if (masked_alarms[5]) priority_r = 4'd5;
      else if (masked_alarms[4]) priority_r = 4'd4;
      else if (masked_alarms[3]) priority_r = 4'd3;
      else if (masked_alarms[2]) priority_r = 4'd2;
      else if (masked_alarms[1]) priority_r = 4'd1;
      else if (masked_alarms[0]) priority_r = 4'd0;
    end else begin
      if (masked_alarms[0]) priority_r = 4'd0;
      else if (masked_alarms[1]) priority_r = 4'd1;
      else if (masked_alarms[2]) priority_r = 4'd2;
      else if (masked_alarms[3]) priority_r = 4'd3;
      else if (masked_alarms[4]) priority_r = 4'd4;
      else if (masked_alarms[5]) priority_r = 4'd5;
      else if (masked_alarms[6]) priority_r = 4'd6;
      else if (masked_alarms[7]) priority_r = 4'd7;
      else if (masked_alarms[8]) priority_r = 4'd8;
      else if (masked_alarms[9]) priority_r = 4'd9;
    end

    if (any_r) begin
      zone_a_r = ((masked_alarms & ZONE_A_MASK) == masked_alarms);
      zone_b_r = ((masked_alarms & ZONE_B_MASK) == masked_alarms);
      zone_one_r = zone_a_r | zone_b_r;
    end
  end

  assign lowest_pos = lowest_r;
  assign highest_pos = highest_r;
  assign priority_pos = priority_r;
  assign priority_valid = any_r;
  assign active_count = count_r;
  assign any_active = any_r;
  assign all_in_zone_a = zone_a_r;
  assign all_in_zone_b = zone_b_r;
  assign all_in_one_zone = zone_one_r;

endmodule
