module transfer_06 (
  input wire [9:0] pixel_a,
  input wire [9:0] pixel_b,
  input wire [9:0] zero_point,
  input wire [9:0] offset,
  input wire clamp_mode,
  input wire [9:0] high_threshold,
  input wire [9:0] low_threshold,
  output reg signed [10:0] contrast,
  output reg [10:0] brightness,
  output reg [10:0] brightness_clamped,
  output reg [10:0] contrast_magnitude,
  output reg high_flag,
  output reg low_flag,
  output reg high_decision,
  output reg low_decision
);

  localparam [10:0] MAX_VALUE = 11'd2047;
  localparam [10:0] MIN_VALUE = 11'd0;
  localparam [10:0] HALF_MAX = 11'd1023;

  reg signed [11:0] contrast_ext;
  reg signed [11:0] contrast_abs_ext;
  reg [11:0] brightness_ext;
  reg [11:0] brightness_sub_ext;
  reg [11:0] brightness_shift_ext;
  reg [11:0] brightness_clamp_ext;
  reg [11:0] high_ext;
  reg [11:0] low_ext;

  always @* begin
    contrast_ext = $signed({1'b0, pixel_a}) - $signed({1'b0, pixel_b});
    contrast = contrast_ext[10:0];

    if (contrast_ext < 0)
      contrast_abs_ext = -contrast_ext;
    else
      contrast_abs_ext = contrast_ext;

    contrast_magnitude = contrast_abs_ext[10:0];

    brightness_ext = {1'b0, pixel_a} + {1'b0, pixel_b};
    brightness_shift_ext = brightness_ext >> 1;
    brightness = brightness_shift_ext[10:0];

    brightness_sub_ext = brightness_ext - {1'b0, offset};

    if (clamp_mode == 1'b0) begin
      if (brightness_sub_ext > MAX_VALUE)
        brightness_clamp_ext = MAX_VALUE;
      else
        brightness_clamp_ext = brightness_sub_ext;
    end else begin
      if (brightness_sub_ext > MAX_VALUE)
        brightness_clamp_ext = MAX_VALUE;
      else if (brightness_sub_ext < MIN_VALUE)
        brightness_clamp_ext = MIN_VALUE;
      else
        brightness_clamp_ext = brightness_sub_ext;
    end

    brightness_clamped = brightness_clamp_ext[10:0];

    high_ext = {1'b0, high_threshold};
    low_ext = {1'b0, low_threshold};

    high_flag = (brightness_clamped > high_threshold);
    low_flag = (brightness_clamped < low_threshold);

    high_decision = high_flag;
    low_decision = low_flag;
  end

endmodule
