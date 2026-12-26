module transfer_15 (
    input wire clk,
    input wire rst,
    input wire sample_valid,
    input wire sample_accept,
    input wire sample_category,
    input wire [7:0] sample_weight,
    input wire read_en,
    input wire clear_en,
    input wire decay_en,
    input wire [1:0] decay_mode,
    output wire [15:0] category_a,
    output wire [15:0] category_b,
    output wire [16:0] total_weight,
    output wire [15:0] high_water,
    output wire overflow_flag,
    output wire read_valid,
    output wire [15:0] read_category_a,
    output wire [15:0] read_category_b
);

    localparam [15:0] MAX_COUNT = 16'hFFFF;
    localparam [16:0] MAX_TOTAL = 17'h1FFFF;

    reg [15:0] count_a_reg;
    reg [15:0] count_b_reg;
    reg [15:0] high_water_reg;
    reg overflow_reg;
    reg read_valid_reg;
    reg [15:0] read_a_reg;
    reg [15:0] read_b_reg;

    reg [15:0] next_a;
    reg [15:0] next_b;
    reg [15:0] next_high_water;
    reg next_overflow;
    reg [16:0] next_total;
    reg [16:0] sum_a;
    reg [16:0] sum_b;
    reg [15:0] decay_a;
    reg [15:0] decay_b;
    reg [15:0] candidate_high;
    reg accepted;

    assign category_a = count_a_reg;
    assign category_b = count_b_reg;
    assign total_weight = {1'b0, count_a_reg} + {1'b0, count_b_reg};
    assign high_water = high_water_reg;
    assign overflow_flag = overflow_reg;
    assign read_valid = read_valid_reg;
    assign read_category_a = read_a_reg;
    assign read_category_b = read_b_reg;

    always @* begin
        accepted = sample_valid & sample_accept;
        next_a = count_a_reg;
        next_b = count_b_reg;
        next_overflow = overflow_reg;
        next_high_water = high_water_reg;

        if (clear_en) begin
            next_a = 16'h0000;
            next_b = 16'h0000;
            next_overflow = 1'b0;
            next_high_water = 16'h0000;
        end else begin
            if (decay_en) begin
                if (decay_mode == 2'b00) begin
                    decay_a = count_a_reg;
                    decay_b = count_b_reg;
                end else if (decay_mode == 2'b01) begin
                    decay_a = {1'b0, count_a_reg[15:1]};
                    decay_b = {1'b0, count_b_reg[15:1]};
                end else if (decay_mode == 2'b10) begin
                    decay_a = {2'b00, count_a_reg[15:2]};
                    decay_b = {2'b00, count_b_reg[15:2]};
                end else begin
                    decay_a = {3'b000, count_a_reg[15:3]};
                    decay_b = {3'b000, count_b_reg[15:3]};
                end
                next_a = decay_a;
                next_b = decay_b;
            end

            if (accepted) begin
                if (sample_category == 1'b0) begin
                    sum_a = {1'b0, next_a} + {9'b000000000, sample_weight};
                    if (sum_a[16] || (sum_a[15:0] > MAX_COUNT)) begin
                        next_a = MAX_COUNT;
                        next_overflow = 1'b1;
                    end else begin
                        next_a = sum_a[15:0];
                    end
                end else begin
                    sum_b = {1'b0, next_b} + {9'b000000000, sample_weight};
                    if (sum_b[16] || (sum_b[15:0] > MAX_COUNT)) begin
                        next_b = MAX_COUNT;
                        next_overflow = 1'b1;
                    end else begin
                        next_b = sum_b[15:0];
                    end
                end
            end

            if (next_a >= next_b) begin
                candidate_high = next_a;
            end else begin
                candidate_high = next_b;
            end
            if (candidate_high > next_high_water) begin
                next_high_water = candidate_high;
            end
        end
    end

    always @(posedge clk) begin
        if (rst) begin
            count_a_reg <= 16'h0000;
            count_b_reg <= 16'h0000;
            high_water_reg <= 16'h0000;
            overflow_reg <= 1'b0;
            read_valid_reg <= 1'b0;
            read_a_reg <= 16'h0000;
            read_b_reg <= 16'h0000;
        end else begin
            count_a_reg <= next_a;
            count_b_reg <= next_b;
            high_water_reg <= next_high_water;
            overflow_reg <= next_overflow;
            if (read_en) begin
                read_valid_reg <= 1'b1;
                read_a_reg <= count_a_reg;
                read_b_reg <= count_b_reg;
            end else begin
                read_valid_reg <= 1'b0;
            end
        end
    end

endmodule
