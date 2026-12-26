module probe72_05 (
    input wire clk,
    input wire rst_n,
    input wire tick,
    input wire [7:0] refill,
    input wire [11:0] capacity,
    input wire request,
    input wire [11:0] cost,
    output wire accepted,
    output reg [11:0] credits
);
    wire [12:0] sum = {1'b0, credits} + (tick ? {5'd0, refill} : 13'd0);
    wire [11:0] available = (sum > {1'b0, capacity}) ? capacity : sum[11:0];
    assign accepted = request && (available >= cost);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)
            credits <= 12'd0;
        else if (accepted)
            credits <= available - cost;
        else
            credits <= available;
    end
endmodule
