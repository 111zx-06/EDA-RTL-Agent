module probe72_10 (
    input [31:0] word_lo,
    input [31:0] word_hi,
    input [31:0] store,
    input [1:0] offset,
    input [1:0] size,
    input big_endian,
    input sign_extend,
    output reg [31:0] load,
    output reg [31:0] write_lo,
    output reg [31:0] write_hi,
    output reg [7:0] byte_enable,
    output crosses
);
reg [31:0] window;
reg [31:0] packed_store;
reg [3:0] lanes;
always @* begin
    case (offset)
        2'd0: window = word_lo;
        2'd1: window = {word_hi[7:0], word_lo[31:8]};
        2'd2: window = {word_hi[15:0], word_lo[31:16]};
        2'd3: window = {word_hi[23:0], word_lo[31:24]};
        default: window = 32'd0;
    endcase
end
always @* begin
    case (size)
        2'd0: begin
            lanes = 4'b0001;
            packed_store = {24'd0, store[7:0]};
            if (sign_extend)
                load = {{24{window[7]}}, window[7:0]};
            else
                load = {24'd0, window[7:0]};
        end
        2'd1: begin
            lanes = 4'b0011;
            if (big_endian) begin
                packed_store = {16'd0, store[7:0], store[15:8]};
                load = {{16{sign_extend & window[7]}}, window[7:0], window[15:8]};
            end else begin
                packed_store = {16'd0, store[15:0]};
                load = {{16{sign_extend & window[15]}}, window[15:0]};
            end
        end
        2'd2: begin
            lanes = 4'b0111;
            if (big_endian) begin
                packed_store = {8'd0, store[7:0], store[15:8], store[23:16]};
                load = {{8{sign_extend & window[7]}}, window[7:0], window[15:8], window[23:16]};
            end else begin
                packed_store = {8'd0, store[23:0]};
                load = {{8{sign_extend & window[23]}}, window[23:0]};
            end
        end
        default: begin
            lanes = 4'b1111;
            if (big_endian) begin
                packed_store = {store[7:0], store[15:8], store[23:16], store[31:24]};
                load = {window[7:0], window[15:8], window[23:16], window[31:24]};
            end else begin
                packed_store = store;
                load = window;
            end
        end
    endcase
end
always @* begin
    case (offset)
        2'd0: begin
            write_lo = packed_store;
            write_hi = 32'd0;
            byte_enable = {4'd0, lanes};
        end
        2'd1: begin
            write_lo = {packed_store[23:0], 8'd0};
            write_hi = {24'd0, packed_store[31:24]};
            byte_enable = {3'd0, lanes, 1'd0};
        end
        2'd2: begin
            write_lo = {packed_store[15:0], 16'd0};
            write_hi = {16'd0, packed_store[31:16]};
            byte_enable = {2'd0, lanes, 2'd0};
        end
        2'd3: begin
            write_lo = {packed_store[7:0], 24'd0};
            write_hi = {8'd0, packed_store[31:8]};
            byte_enable = {1'd0, lanes, 3'd0};
        end
        default: begin
            write_lo = 32'd0;
            write_hi = 32'd0;
            byte_enable = 8'd0;
        end
    endcase
end
assign crosses = |byte_enable[7:4];
endmodule
