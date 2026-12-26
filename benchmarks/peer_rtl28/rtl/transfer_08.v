module transfer_08 (
    input wire [11:0] slot_avail,
    input wire [11:0] slot_mask,
    input wire slot_dir,
    output reg [11:0] slot_free,
    output reg [3:0] slot_count,
    output reg [3:0] slot_first,
    output reg [3:0] slot_second,
    output reg [11:0] slot_grant,
    output reg slot_first_valid,
    output reg slot_second_valid,
    output reg slot_adjacent
);

    localparam [3:0] SLOT_NONE = 4'd12;
    localparam [11:0] SLOT_ZERO = 12'd0;
    localparam [11:0] SLOT_ONE = 12'd1;

    reg [11:0] scan_vec;
    reg [11:0] scan_mask;
    reg [3:0] scan_idx;
    reg [3:0] found_count;
    reg [3:0] first_idx;
    reg [3:0] second_idx;
    reg [11:0] grant_vec;
    reg first_seen;
    reg second_seen;
    reg [3:0] count_tmp;

    always @* begin
        slot_free = slot_avail & slot_mask;
        slot_count = 4'd0;
        slot_first = SLOT_NONE;
        slot_second = SLOT_NONE;
        slot_grant = SLOT_ZERO;
        slot_first_valid = 1'b0;
        slot_second_valid = 1'b0;
        slot_adjacent = 1'b0;

        scan_vec = slot_free;
        scan_mask = SLOT_ZERO;
        scan_idx = 4'd0;
        found_count = 4'd0;
        first_idx = SLOT_NONE;
        second_idx = SLOT_NONE;
        grant_vec = SLOT_ZERO;
        first_seen = 1'b0;
        second_seen = 1'b0;
        count_tmp = 4'd0;

        if (slot_dir == 1'b0) begin
            scan_mask = 12'b000000000001;
            scan_idx = 4'd0;
        end else begin
            scan_mask = 12'b100000000000;
            scan_idx = 4'd11;
        end

        if ((scan_vec & scan_mask) != SLOT_ZERO) begin
            count_tmp = count_tmp + 4'd1;
            if (first_seen == 1'b0) begin
                first_idx = scan_idx;
                first_seen = 1'b1;
            end else if (second_seen == 1'b0) begin
                second_idx = scan_idx;
                second_seen = 1'b1;
            end
        end

        if (slot_dir == 1'b0) begin
            scan_mask = 12'b000000000010;
            scan_idx = 4'd1;
        end else begin
            scan_mask = 12'b010000000000;
            scan_idx = 4'd10;
        end

        if ((scan_vec & scan_mask) != SLOT_ZERO) begin
            count_tmp = count_tmp + 4'd1;
            if (first_seen == 1'b0) begin
                first_idx = scan_idx;
                first_seen = 1'b1;
            end else if (second_seen == 1'b0) begin
                second_idx = scan_idx;
                second_seen = 1'b1;
            end
        end

        if (slot_dir == 1'b0) begin
            scan_mask = 12'b000000000100;
            scan_idx = 4'd2;
        end else begin
            scan_mask = 12'b001000000000;
            scan_idx = 4'd9;
        end

        if ((scan_vec & scan_mask) != SLOT_ZERO) begin
            count_tmp = count_tmp + 4'd1;
            if (first_seen == 1'b0) begin
                first_idx = scan_idx;
                first_seen = 1'b1;
            end else if (second_seen == 1'b0) begin
                second_idx = scan_idx;
                second_seen = 1'b1;
            end
        end

        if (slot_dir == 1'b0) begin
            scan_mask = 12'b000000001000;
            scan_idx = 4'd3;
        end else begin
            scan_mask = 12'b000100000000;
            scan_idx = 4'd8;
        end

        if ((scan_vec & scan_mask) != SLOT_ZERO) begin
            count_tmp = count_tmp + 4'd1;
            if (first_seen == 1'b0) begin
                first_idx = scan_idx;
                first_seen = 1'b1;
            end else if (second_seen == 1'b0) begin
                second_idx = scan_idx;
                second_seen = 1'b1;
            end
        end

        if (slot_dir == 1'b0) begin
            scan_mask = 12'b000000010000;
            scan_idx = 4'd4;
        end else begin
            scan_mask = 12'b000010000000;
            scan_idx = 4'd7;
        end

        if ((scan_vec & scan_mask) != SLOT_ZERO) begin
            count_tmp = count_tmp + 4'd1;
            if (first_seen == 1'b0) begin
                first_idx = scan_idx;
                first_seen = 1'b1;
            end else if (second_seen == 1'b0) begin
                second_idx = scan_idx;
                second_seen = 1'b1;
            end
        end

        if (slot_dir == 1'b0) begin
            scan_mask = 12'b000000100000;
            scan_idx = 4'd5;
        end else begin
            scan_mask = 12'b000001000000;
            scan_idx = 4'd6;
        end

        if ((scan_vec & scan_mask) != SLOT_ZERO) begin
            count_tmp = count_tmp + 4'd1;
            if (first_seen == 1'b0) begin
                first_idx = scan_idx;
                first_seen = 1'b1;
            end else if (second_seen == 1'b0) begin
                second_idx = scan_idx;
                second_seen = 1'b1;
            end
        end

        if (slot_dir == 1'b0) begin
            scan_mask = 12'b000001000000;
            scan_idx = 4'd6;
        end else begin
            scan_mask = 12'b000000100000;
            scan_idx = 4'd5;
        end

        if ((scan_vec & scan_mask) != SLOT_ZERO) begin
            count_tmp = count_tmp + 4'd1;
            if (first_seen == 1'b0) begin
                first_idx = scan_idx;
                first_seen = 1'b1;
            end else if (second_seen == 1'b0) begin
                second_idx = scan_idx;
                second_seen = 1'b1;
            end
        end

        if (slot_dir == 1'b0) begin
            scan_mask = 12'b000010000000;
            scan_idx = 4'd7;
        end else begin
            scan_mask = 12'b000000010000;
            scan_idx = 4'd4;
        end

        if ((scan_vec & scan_mask) != SLOT_ZERO) begin
            count_tmp = count_tmp + 4'd1;
            if (first_seen == 1'b0) begin
                first_idx = scan_idx;
                first_seen = 1'b1;
            end else if (second_seen == 1'b0) begin
                second_idx = scan_idx;
                second_seen = 1'b1;
            end
        end

        if (slot_dir == 1'b0) begin
            scan_mask = 12'b000100000000;
            scan_idx = 4'd8;
        end else begin
            scan_mask = 12'b000000001000;
            scan_idx = 4'd3;
        end

        if ((scan_vec & scan_mask) != SLOT_ZERO) begin
            count_tmp = count_tmp + 4'd1;
            if (first_seen == 1'b0) begin
                first_idx = scan_idx;
                first_seen = 1'b1;
            end else if (second_seen == 1'b0) begin
                second_idx = scan_idx;
                second_seen = 1'b1;
            end
        end

        if (slot_dir == 1'b0) begin
            scan_mask = 12'b001000000000;
            scan_idx = 4'd9;
        end else begin
            scan_mask = 12'b000000000100;
            scan_idx = 4'd2;
        end

        if ((scan_vec & scan_mask) != SLOT_ZERO) begin
            count_tmp = count_tmp + 4'd1;
            if (first_seen == 1'b0) begin
                first_idx = scan_idx;
                first_seen = 1'b1;
            end else if (second_seen == 1'b0) begin
                second_idx = scan_idx;
                second_seen = 1'b1;
            end
        end

        if (slot_dir == 1'b0) begin
            scan_mask = 12'b010000000000;
            scan_idx = 4'd10;
        end else begin
            scan_mask = 12'b000000000010;
            scan_idx = 4'd1;
        end

        if ((scan_vec & scan_mask) != SLOT_ZERO) begin
            count_tmp = count_tmp + 4'd1;
            if (first_seen == 1'b0) begin
                first_idx = scan_idx;
                first_seen = 1'b1;
            end else if (second_seen == 1'b0) begin
                second_idx = scan_idx;
                second_seen = 1'b1;
            end
        end

        if (slot_dir == 1'b0) begin
            scan_mask = 12'b100000000000;
            scan_idx = 4'd11;
        end else begin
            scan_mask = 12'b000000000001;
            scan_idx = 4'd0;
        end

        if ((scan_vec & scan_mask) != SLOT_ZERO) begin
            count_tmp = count_tmp + 4'd1;
            if (first_seen == 1'b0) begin
                first_idx = scan_idx;
                first_seen = 1'b1;
            end else if (second_seen == 1'b0) begin
                second_idx = scan_idx;
                second_seen = 1'b1;
            end
        end

        slot_count = count_tmp;
        slot_first = first_idx;
        slot_second = second_idx;
        slot_first_valid = first_seen;
        slot_second_valid = second_seen;

        if (first_seen == 1'b1) begin
            grant_vec = grant_vec | (SLOT_ONE << first_idx);
        end
        if (second_seen == 1'b1) begin
            grant_vec = grant_vec | (SLOT_ONE << second_idx);
        end
        slot_grant = grant_vec;

        if ((first_seen == 1'b1) && (second_seen == 1'b1)) begin
            if ((first_idx > second_idx) && ((first_idx - second_idx) == 4'd1)) begin
                slot_adjacent = 1'b1;
            end else if ((second_idx > first_idx) && ((second_idx - first_idx) == 4'd1)) begin
                slot_adjacent = 1'b1;
            end else begin
                slot_adjacent = 1'b0;
            end
        end else begin
            slot_adjacent = 1'b0;
        end
    end

endmodule
