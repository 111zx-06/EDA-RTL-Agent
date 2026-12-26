module probe72_08 (
    input wire clk,
    input wire rst_n,
    input wire [11:0] pins,
    input wire [11:0] rising_en,
    input wire [11:0] falling_en,
    input wire [11:0] clear,
    input wire [11:0] mask,
    output reg [11:0] pending,
    output wire irq
);
    reg [11:0] previous;
    wire [11:0] rising = pins & ~previous;
    wire [11:0] falling = ~pins & previous;
    wire [11:0] events = (rising & rising_en) | (falling & falling_en);
    assign irq = |(pending & ~mask);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            previous <= 12'b0;
            pending <= 12'b0;
        end else begin
            previous <= pins;
            pending <= (pending & ~clear) | events;
        end
    end
endmodule
