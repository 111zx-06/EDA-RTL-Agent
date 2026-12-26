module transfer_05 (
  input wire signed [7:0] sample_a,
  input wire signed [7:0] sample_b,
  input wire signed [7:0] sample_c,
  input wire signed [7:0] trim_value,
  input wire [7:0] range_limit,
  input wire clip_enable,
  output reg signed [7:0] sorted_min,
  output reg signed [7:0] sorted_max,
  output reg signed [7:0] sorted_median,
  output reg range_exceeded,
  output reg signed [7:0] closest_to_zero,
  output reg signed [7:0] adjusted_median,
  output reg signed [7:0] clipped_adjusted_median,
  output reg clip_active,
  output reg tie_flag,
  output reg signed [7:0] signed_range
);
  reg signed [7:0] low_ab;
  reg signed [7:0] high_ab;
  reg signed [7:0] low_bc;
  reg signed [7:0] high_bc;
  reg signed [7:0] low_ac;
  reg signed [7:0] high_ac;
  reg signed [7:0] min_ab;
  reg signed [7:0] max_ab;
  reg signed [7:0] min_bc;
  reg signed [7:0] max_bc;
  reg signed [7:0] min_ac;
  reg signed [7:0] max_ac;
  reg signed [7:0] median_ab;
  reg signed [7:0] median_bc;
  reg signed [7:0] median_ac;
  reg signed [7:0] abs_a;
  reg signed [7:0] abs_b;
  reg signed [7:0] abs_c;
  reg signed [7:0] adjusted_sum;
  reg signed [8:0] adjusted_wide;
  reg signed [8:0] clip_low;
  reg signed [8:0] clip_high;
  reg [8:0] range_wide;

  always @* begin
    low_ab = sample_a;
    high_ab = sample_b;
    if (sample_a > sample_b) begin
      low_ab = sample_b;
      high_ab = sample_a;
    end
    low_bc = sample_b;
    high_bc = sample_c;
    if (sample_b > sample_c) begin
      low_bc = sample_c;
      high_bc = sample_b;
    end
    low_ac = sample_a;
    high_ac = sample_c;
    if (sample_a > sample_c) begin
      low_ac = sample_c;
      high_ac = sample_a;
    end

    min_ab = low_ab;
    max_ab = high_ab;
    min_bc = low_bc;
    max_bc = high_bc;
    min_ac = low_ac;
    max_ac = high_ac;

    sorted_min = min_ab;
    if (min_bc < sorted_min)
      sorted_min = min_bc;
    if (min_ac < sorted_min)
      sorted_min = min_ac;

    sorted_max = max_ab;
    if (max_bc > sorted_max)
      sorted_max = max_bc;
    if (max_ac > sorted_max)
      sorted_max = max_ac;

    median_ab = sample_a;
    if ((sample_a >= sample_b) && (sample_a <= sample_c))
      median_ab = sample_a;
    else if ((sample_b >= sample_a) && (sample_b <= sample_c))
      median_ab = sample_b;
    else
      median_ab = sample_c;

    median_bc = sample_b;
    if ((sample_b >= sample_c) && (sample_b <= sample_a))
      median_bc = sample_b;
    else if ((sample_c >= sample_b) && (sample_c <= sample_a))
      median_bc = sample_c;
    else
      median_bc = sample_a;

    median_ac = sample_a;
    if ((sample_a >= sample_c) && (sample_a <= sample_b))
      median_ac = sample_a;
    else if ((sample_c >= sample_a) && (sample_c <= sample_b))
      median_ac = sample_c;
    else
      median_ac = sample_b;

    sorted_median = median_ab;
    if ((sample_a == sample_b) && (sample_b == sample_c))
      sorted_median = sample_a;
    else if ((sample_a == sample_b) && (sample_a < sample_c))
      sorted_median = sample_a;
    else if ((sample_a == sample_b) && (sample_a > sample_c))
      sorted_median = sample_a;
    else if ((sample_b == sample_c) && (sample_b < sample_a))
      sorted_median = sample_b;
    else if ((sample_b == sample_c) && (sample_b > sample_a))
      sorted_median = sample_b;
    else if ((sample_a == sample_c) && (sample_a < sample_b))
      sorted_median = sample_a;
    else if ((sample_a == sample_c) && (sample_a > sample_b))
      sorted_median = sample_a;
    else if ((sample_a < sample_b) && (sample_b < sample_c))
      sorted_median = sample_b;
    else if ((sample_c < sample_b) && (sample_b < sample_a))
      sorted_median = sample_b;
    else if ((sample_b < sample_a) && (sample_a < sample_c))
      sorted_median = sample_a;
    else if ((sample_c < sample_a) && (sample_a < sample_b))
      sorted_median = sample_a;
    else if ((sample_a < sample_c) && (sample_c < sample_b))
      sorted_median = sample_c;
    else if ((sample_b < sample_c) && (sample_c < sample_a))
      sorted_median = sample_c;
    else
      sorted_median = median_bc;

    range_wide = sorted_max - sorted_min;
    signed_range = range_wide[7:0];
    range_exceeded = 1'b0;
    if (range_wide > range_limit)
      range_exceeded = 1'b1;

    abs_a = sample_a;
    if (sample_a < 0)
      abs_a = -sample_a;
    abs_b = sample_b;
    if (sample_b < 0)
      abs_b = -sample_b;
    abs_c = sample_c;
    if (sample_c < 0)
      abs_c = -sample_c;

    closest_to_zero = sample_a;
    if (abs_b < abs_a)
      closest_to_zero = sample_b;
    else if ((abs_b == abs_a) && (sample_b > sample_a))
      closest_to_zero = sample_b;
    if (abs_c < abs_a)
      closest_to_zero = sample_c;
    else if ((abs_c == abs_a) && (sample_c > sample_a))
      closest_to_zero = sample_c;
    if ((abs_b == abs_a) && (abs_c == abs_a)) begin
      closest_to_zero = sample_a;
      if (sample_b > closest_to_zero)
        closest_to_zero = sample_b;
      if (sample_c > closest_to_zero)
        closest_to_zero = sample_c;
    end

    adjusted_sum = sorted_median + trim_value;
    adjusted_wide = adjusted_sum;
    adjusted_median = adjusted_sum;

    clip_low = -9'sd128;
    clip_high = 9'sd127;
    clip_active = 1'b0;
    clipped_adjusted_median = adjusted_median;
    if (clip_enable) begin
      if (adjusted_wide < clip_low) begin
        clipped_adjusted_median = -8'sd128;
        clip_active = 1'b1;
      end else if (adjusted_wide > clip_high) begin
        clipped_adjusted_median = 8'sd127;
        clip_active = 1'b1;
      end else begin
        clipped_adjusted_median = adjusted_wide[7:0];
        clip_active = 1'b0;
      end
    end

    tie_flag = 1'b0;
    if ((sample_a == sample_b) || (sample_b == sample_c) || (sample_a == sample_c))
      tie_flag = 1'b1;
  end
endmodule
