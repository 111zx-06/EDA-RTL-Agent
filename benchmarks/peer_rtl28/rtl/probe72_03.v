module probe72_03 (
    input wire [31:0] window,
    input wire [1:0] offset,
    input wire halfword,
    input wire big_endian,
    input wire sign_extend,
    output reg [31:0] value,
    output wire need_more
);
    wire [31:0] aligned = window >> {offset, 3'b000};
    wire [7:0] first = aligned[7:0];
    wire [7:0] second = aligned[15:8];
    wire [15:0] pair = big_endian ? {first, second} : {second, first};
    assign need_more = halfword && (offset == 2'd3);

    always @* begin
        if (need_more)
            value = 32'b0;
        else if (halfword)
            value = {{16{sign_extend && pair[15]}}, pair};
        else
            value = {{24{sign_extend && first[7]}}, first};
    end
endmodule
