module probe72_02 (
    input wire [9:0] left,
    input wire [9:0] center,
    input wire [9:0] right,
    output reg [9:0] median
);
    always @* begin
        if (left <= center) begin
            if (center <= right)
                median = center;
            else if (left <= right)
                median = right;
            else
                median = left;
        end else begin
            if (left <= right)
                median = left;
            else if (center <= right)
                median = right;
            else
                median = center;
        end
    end
endmodule
