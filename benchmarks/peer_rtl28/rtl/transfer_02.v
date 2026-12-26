module transfer_02 (
    input  wire signed [8:0] telemetry,
    input  wire signed [8:0] reference,
    input  wire              invert_enable,
    input  wire              gain_two_enable,
    input  wire        [1:0] bound_select,
    output reg  signed [9:0] limited_sample,
    output reg         [2:0] coarse_quant,
    output reg               positive_saturation,
    output reg               negative_saturation
);

    localparam signed [9:0] BOUND_ZERO = 10'sd0;
    localparam signed [9:0] BOUND_LOW  = 10'sd64;
    localparam signed [9:0] BOUND_MID  = 10'sd256;
    localparam signed [9:0] BOUND_HIGH = 10'sd511;

    reg signed [9:0] telemetry_ext;
    reg signed [9:0] reference_ext;
    reg signed [9:0] polarity_value;
    reg signed [9:0] scaled_value;
    reg signed [9:0] selected_bound;
    reg signed [9:0] limited_value;

    always @* begin
        telemetry_ext = {telemetry[8], telemetry};
        reference_ext = {reference[8], reference};

        if (invert_enable) begin
            polarity_value = -telemetry_ext;
        end else begin
            polarity_value = telemetry_ext;
        end

        if (gain_two_enable) begin
            scaled_value = polarity_value <<< 1;
        end else begin
            scaled_value = polarity_value;
        end

        case (bound_select)
            2'b00: selected_bound = BOUND_ZERO;
            2'b01: selected_bound = BOUND_LOW;
            2'b10: selected_bound = BOUND_MID;
            default: selected_bound = BOUND_HIGH;
        endcase

        if (scaled_value > selected_bound) begin
            limited_value = selected_bound;
            positive_saturation = 1'b1;
            negative_saturation = 1'b0;
        end else if (scaled_value < -selected_bound) begin
            limited_value = -selected_bound;
            positive_saturation = 1'b0;
            negative_saturation = 1'b1;
        end else begin
            limited_value = scaled_value;
            positive_saturation = 1'b0;
            negative_saturation = 1'b0;
        end

        limited_sample = limited_value;

        if (limited_value < -reference_ext) begin
            coarse_quant = 3'b000;
        end else if (limited_value < reference_ext) begin
            coarse_quant = 3'b001;
        end else if (limited_value < (reference_ext <<< 1)) begin
            coarse_quant = 3'b010;
        end else if (limited_value < (reference_ext <<< 2)) begin
            coarse_quant = 3'b011;
        end else if (limited_value < (reference_ext <<< 3)) begin
            coarse_quant = 3'b100;
        end else if (limited_value < (reference_ext <<< 4)) begin
            coarse_quant = 3'b101;
        end else if (limited_value < (reference_ext <<< 5)) begin
            coarse_quant = 3'b110;
        end else begin
            coarse_quant = 3'b111;
        end
    end

endmodule
