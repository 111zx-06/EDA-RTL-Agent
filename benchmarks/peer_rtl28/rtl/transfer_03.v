module transfer_03 (
    input  wire [9:0]  byte_addr,
    input  wire [2:0]  byte_size,
    input  wire [1:0]  byte_order,
    input  wire        direction,
    input  wire        wrap_enable,
    input  wire [9:0]  page_limit,
    output reg  [7:0]  word_addr0,
    output reg  [7:0]  word_addr1,
    output reg  [3:0]  byte_enable0,
    output reg  [3:0]  byte_enable1,
    output reg         second_word_valid,
    output reg         page_cross,
    output reg         page_limit_hit,
    output reg         wrap_active,
    output reg         invalid_size,
    output reg  [2:0]  transfer_bytes,
    output reg         big_endian
);

    localparam [2:0] SIZE_1 = 3'd1;
    localparam [2:0] SIZE_2 = 3'd2;
    localparam [2:0] SIZE_3 = 3'd3;
    localparam [2:0] SIZE_4 = 3'd4;

    localparam [1:0] ORDER_LITTLE = 2'd0;
    localparam [1:0] ORDER_BIG    = 2'd1;

    reg [9:0] start_addr;
    reg [9:0] end_addr;
    reg [9:0] first_word_base;
    reg [9:0] second_word_base;
    reg [3:0] first_mask;
    reg [3:0] second_mask;
    reg [1:0] start_offset;
    reg [2:0] span;
    reg       crosses_word;
    reg       crosses_page;
    reg       crosses_limit;
    reg       wrap_needed;
    reg [9:0] wrapped_start;
    reg [9:0] wrapped_end;

    always @* begin
        start_addr      = byte_addr;
        end_addr        = byte_addr;
        first_word_base = {byte_addr[9:2], 2'b00};
        second_word_base = first_word_base + 10'd4;
        first_mask      = 4'b0000;
        second_mask     = 4'b0000;
        start_offset    = byte_addr[1:0];
        span            = 3'd0;
        crosses_word    = 1'b0;
        crosses_page    = 1'b0;
        crosses_limit   = 1'b0;
        wrap_needed     = 1'b0;
        wrapped_start   = byte_addr;
        wrapped_end     = byte_addr;

        word_addr0      = first_word_base[9:2];
        word_addr1      = second_word_base[9:2];
        byte_enable0    = 4'b0000;
        byte_enable1    = 4'b0000;
        second_word_valid = 1'b0;
        page_cross      = 1'b0;
        page_limit_hit  = 1'b0;
        wrap_active     = 1'b0;
        invalid_size    = 1'b0;
        transfer_bytes  = 3'd0;
        big_endian      = 1'b0;

        if ((byte_size == SIZE_1) || (byte_size == SIZE_2) ||
            (byte_size == SIZE_3) || (byte_size == SIZE_4)) begin
            transfer_bytes = byte_size;
            span = byte_size;
        end else begin
            invalid_size = 1'b1;
            transfer_bytes = 3'd0;
            span = 3'd0;
        end

        if (byte_order == ORDER_BIG) begin
            big_endian = 1'b1;
        end else begin
            big_endian = 1'b0;
        end

        if (invalid_size == 1'b0) begin
            end_addr = byte_addr + {7'd0, span} - 10'd1;

            if (start_offset == 2'd0) begin
                first_mask = 4'b0001;
            end else if (start_offset == 2'd1) begin
                first_mask = 4'b0010;
            end else if (start_offset == 2'd2) begin
                first_mask = 4'b0100;
            end else begin
                first_mask = 4'b1000;
            end

            if (span == SIZE_1) begin
                second_mask = 4'b0000;
            end else if (span == SIZE_2) begin
                if (start_offset == 2'd0) begin
                    first_mask = 4'b0011;
                    second_mask = 4'b0000;
                end else if (start_offset == 2'd1) begin
                    first_mask = 4'b0110;
                    second_mask = 4'b0000;
                end else if (start_offset == 2'd2) begin
                    first_mask = 4'b1100;
                    second_mask = 4'b0000;
                end else begin
                    first_mask = 4'b1000;
                    second_mask = 4'b0001;
                end
            end else if (span == SIZE_3) begin
                if (start_offset == 2'd0) begin
                    first_mask = 4'b0111;
                    second_mask = 4'b0000;
                end else if (start_offset == 2'd1) begin
                    first_mask = 4'b1110;
                    second_mask = 4'b0000;
                end else if (start_offset == 2'd2) begin
                    first_mask = 4'b1100;
                    second_mask = 4'b0001;
                end else begin
                    first_mask = 4'b1000;
                    second_mask = 4'b0011;
                end
            end else begin
                if (start_offset == 2'd0) begin
                    first_mask = 4'b1111;
                    second_mask = 4'b0000;
                end else if (start_offset == 2'd1) begin
                    first_mask = 4'b1110;
                    second_mask = 4'b0001;
                end else if (start_offset == 2'd2) begin
                    first_mask = 4'b1100;
                    second_mask = 4'b0011;
                end else begin
                    first_mask = 4'b1000;
                    second_mask = 4'b0111;
                end
            end

            if (second_mask != 4'b0000) begin
                crosses_word = 1'b1;
            end else begin
                crosses_word = 1'b0;
            end

            if (byte_addr[9:2] != end_addr[9:2]) begin
                crosses_page = 1'b1;
            end else begin
                crosses_page = 1'b0;
            end

            if ((byte_addr <= page_limit) && (end_addr > page_limit)) begin
                crosses_limit = 1'b1;
            end else begin
                crosses_limit = 1'b0;
            end

            if ((wrap_enable == 1'b1) && (crosses_limit == 1'b1)) begin
                wrap_needed = 1'b1;
            end else begin
                wrap_needed = 1'b0;
            end

            if (wrap_needed == 1'b1) begin
                wrapped_start = {byte_addr[9:2], 2'b00};
                wrapped_end = wrapped_start + {7'd0, span} - 10'd1;
                first_word_base = wrapped_start;
                second_word_base = wrapped_start + 10'd4;
                word_addr0 = first_word_base[9:2];
                word_addr1 = second_word_base[9:2];
                byte_enable0 = first_mask;
                byte_enable1 = second_mask;
                second_word_valid = crosses_word;
                page_cross = crosses_page;
                page_limit_hit = crosses_limit;
                wrap_active = 1'b1;
            end else begin
                byte_enable0 = first_mask;
                byte_enable1 = second_mask;
                second_word_valid = crosses_word;
                page_cross = crosses_page;
                page_limit_hit = crosses_limit;
                wrap_active = 1'b0;
            end

            if (direction == 1'b1) begin
                if (big_endian == 1'b1) begin
                    byte_enable0 = first_mask;
                    byte_enable1 = second_mask;
                end else begin
                    byte_enable0 = first_mask;
                    byte_enable1 = second_mask;
                end
            end else begin
                if (big_endian == 1'b1) begin
                    byte_enable0 = first_mask;
                    byte_enable1 = second_mask;
                end else begin
                    byte_enable0 = first_mask;
                    byte_enable1 = second_mask;
                end
            end
        end else begin
            word_addr0 = first_word_base[9:2];
            word_addr1 = second_word_base[9:2];
            byte_enable0 = 4'b0000;
            byte_enable1 = 4'b0000;
            second_word_valid = 1'b0;
            page_cross = 1'b0;
            page_limit_hit = 1'b0;
            wrap_active = 1'b0;
            transfer_bytes = 3'd0;
            big_endian = 1'b0;
        end
    end

endmodule
