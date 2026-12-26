module probe72_01 (
    input wire [7:0] request,
    input wire [7:0] enable,
    input wire [2:0] start,
    output reg [7:0] grant,
    output wire valid
);
    wire [7:0] active = request & enable;
    wire [7:0] upper = active & (8'hff << start);
    wire [7:0] pending = (|upper) ? upper : active;
    assign valid = |active;

    always @* begin
        if      (pending[0]) grant = 8'h01;
        else if (pending[1]) grant = 8'h02;
        else if (pending[2]) grant = 8'h04;
        else if (pending[3]) grant = 8'h08;
        else if (pending[4]) grant = 8'h10;
        else if (pending[5]) grant = 8'h20;
        else if (pending[6]) grant = 8'h40;
        else if (pending[7]) grant = 8'h80;
        else                 grant = 8'h00;
    end
endmodule
