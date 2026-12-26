module probe72_07 (
    input wire clk,
    input wire rst_n,
    input wire restart,
    input wire advance,
    input wire [10:0] last_x,
    input wire [9:0] last_y,
    output reg [10:0] x,
    output reg [9:0] y,
    output reg line_done,
    output reg frame_done
);
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            x <= 11'd0;
            y <= 10'd0;
            line_done <= 1'b0;
            frame_done <= 1'b0;
        end else begin
            line_done <= 1'b0;
            frame_done <= 1'b0;
            if (restart) begin
                x <= 11'd0;
                y <= 10'd0;
            end else if (advance) begin
                if (x == last_x) begin
                    line_done <= 1'b1;
                    x <= 11'd0;
                    if (y == last_y) begin
                        y <= 10'd0;
                        frame_done <= 1'b1;
                    end else begin
                        y <= y + 10'd1;
                    end
                end else begin
                    x <= x + 11'd1;
                end
            end
        end
    end
endmodule
