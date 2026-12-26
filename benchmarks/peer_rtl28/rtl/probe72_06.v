module probe72_06 (
    input wire clk,
    input wire rst_n,
    input wire in_valid,
    input wire [7:0] symbol,
    input wire flush,
    output reg out_valid,
    output reg [7:0] out_symbol,
    output reg [7:0] out_count
);
    reg [7:0] current;
    reg [7:0] count;
    wire split = in_valid && ((symbol != current) || (count == 8'hff));
    wire emit = (count != 0) && (flush || split);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            current <= 8'b0;
            count <= 8'b0;
            out_valid <= 1'b0;
            out_symbol <= 8'b0;
            out_count <= 8'b0;
        end else begin
            out_valid <= emit;
            if (emit) begin
                out_symbol <= current;
                out_count <= count;
            end
            if (in_valid) begin
                if (emit || count == 0) begin
                    current <= symbol;
                    count <= 8'd1;
                end else begin
                    count <= count + 8'd1;
                end
            end else if (flush) begin
                count <= 8'b0;
            end
        end
    end
endmodule
