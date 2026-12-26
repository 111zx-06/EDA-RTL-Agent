module transfer_01 (
    input wire [6:0] score0,
    input wire [6:0] score1,
    input wire [6:0] score2,
    input wire [1:0] tag0,
    input wire [1:0] tag1,
    input wire [1:0] tag2,
    input wire [2:0] disqualify,
    input wire [6:0] min_score,
    output reg [1:0] top_tag,
    output reg [6:0] top_score,
    output reg [1:0] second_tag,
    output reg [6:0] second_score,
    output reg tie_flag,
    output reg [1:0] fallback_code
);

    localparam [1:0] FALLBACK_NONE = 2'b00;
    localparam [1:0] FALLBACK_ONE = 2'b01;
    localparam [1:0] FALLBACK_ZERO = 2'b10;

    reg valid0;
    reg valid1;
    reg valid2;
    reg [6:0] best_score;
    reg [1:0] best_tag;
    reg [1:0] best_index;
    reg [6:0] next_score;
    reg [1:0] next_tag;
    reg [1:0] next_index;
    reg [6:0] third_score;
    reg [1:0] third_tag;
    reg [1:0] third_index;
    reg [6:0] temp_score;
    reg [1:0] temp_tag;
    reg [1:0] temp_index;

    always @* begin
        valid0 = (disqualify[0] == 1'b0) && (score0 >= min_score);
        valid1 = (disqualify[1] == 1'b0) && (score1 >= min_score);
        valid2 = (disqualify[2] == 1'b0) && (score2 >= min_score);

        best_score = 7'd0;
        best_tag = 2'd0;
        best_index = 2'd3;
        next_score = 7'd0;
        next_tag = 2'd0;
        next_index = 2'd3;
        third_score = 7'd0;
        third_tag = 2'd0;
        third_index = 2'd3;

        if (valid0) begin
            best_score = score0;
            best_tag = tag0;
            best_index = 2'd0;
        end

        if (valid1) begin
            if ((best_index == 2'd3) || (score1 > best_score) || ((score1 == best_score) && (2'd1 < best_index))) begin
                next_score = best_score;
                next_tag = best_tag;
                next_index = best_index;
                best_score = score1;
                best_tag = tag1;
                best_index = 2'd1;
            end else begin
                next_score = score1;
                next_tag = tag1;
                next_index = 2'd1;
            end
        end

        if (valid2) begin
            if ((best_index == 2'd3) || (score2 > best_score) || ((score2 == best_score) && (2'd2 < best_index))) begin
                third_score = next_score;
                third_tag = next_tag;
                third_index = next_index;
                next_score = best_score;
                next_tag = best_tag;
                next_index = best_index;
                best_score = score2;
                best_tag = tag2;
                best_index = 2'd2;
            end else if ((next_index == 2'd3) || (score2 > next_score) || ((score2 == next_score) && (2'd2 < next_index))) begin
                third_score = next_score;
                third_tag = next_tag;
                third_index = next_index;
                next_score = score2;
                next_tag = tag2;
                next_index = 2'd2;
            end else begin
                third_score = score2;
                third_tag = tag2;
                third_index = 2'd2;
            end
        end

        temp_score = 7'd0;
        temp_tag = 2'd0;
        temp_index = 2'd3;

        top_score = best_score;
        top_tag = best_tag;
        second_score = next_score;
        second_tag = next_tag;
        tie_flag = 1'b0;
        fallback_code = FALLBACK_NONE;

        if (best_index == 2'd3) begin
            top_score = 7'd0;
            top_tag = 2'd0;
            second_score = 7'd0;
            second_tag = 2'd0;
            tie_flag = 1'b0;
            fallback_code = FALLBACK_ZERO;
        end else if (next_index == 2'd3) begin
            top_score = best_score;
            top_tag = best_tag;
            second_score = 7'd0;
            second_tag = 2'd0;
            tie_flag = 1'b0;
            fallback_code = FALLBACK_ONE;
        end else begin
            top_score = best_score;
            top_tag = best_tag;
            second_score = next_score;
            second_tag = next_tag;
            tie_flag = (best_score == next_score);
            fallback_code = FALLBACK_NONE;
        end

        if (third_index != 2'd3) begin
            temp_score = third_score;
            temp_tag = third_tag;
            temp_index = third_index;
        end
    end

endmodule
