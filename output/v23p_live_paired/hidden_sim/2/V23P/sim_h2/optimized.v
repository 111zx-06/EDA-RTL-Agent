`timescale 1ns/1ps
module packet_fsm_ctrl (
    input  wire       pclk,
    input  wire       s_rst,
    input  wire       sof_i,
    input  wire       eof_i,
    input  wire       vld_i,
    input  wire [7:0] data_i,
    input  wire [1:0] mode_i,
    output reg        pkt_done,
    output reg        pkt_err,
    output reg  [7:0] checksum_o,
    output reg  [3:0] byte_cnt_o
);
    localparam [2:0] ST_IDLE = 3'd0;
    localparam [2:0] ST_HDR  = 3'd1;
    localparam [2:0] ST_PAY  = 3'd2;
    localparam [2:0] ST_FIN  = 3'd3;
    localparam [2:0] ST_ERR  = 3'd4;

    reg [2:0] cur_st;
    reg [7:0] acc_xor;
    reg [7:0] acc_sum;
    reg [3:0] cnt_r;

    // Data-path precomputation, decoupled from mode_i.
    wire [7:0] next_xor = acc_xor ^ data_i;
    wire [7:0] next_sum = acc_sum + data_i;

    // Share one adder for both (next_xor + next_sum) and the base sum:
    // xor_plus_sum = next_sum + next_xor.
    wire [7:0] xor_plus_sum = next_sum + next_xor;
    wire [7:0] inv_sum      = ~next_sum;
    wire [7:0] xor_inv_sum  = next_xor ^ inv_sum;

    // Balanced 2-level mode selection tree.
    wire [7:0] chk_lo = (mode_i[0]) ? next_sum : next_xor;
    wire [7:0] chk_hi = (mode_i[0]) ? xor_inv_sum : xor_plus_sum;
    wire [7:0] comb_chk = (mode_i[1]) ? chk_hi : chk_lo;

    always @(posedge pclk) begin
        if (s_rst) begin
            cur_st     <= ST_IDLE;
            acc_xor    <= 8'd0;
            acc_sum    <= 8'd0;
            cnt_r      <= 4'd0;
            pkt_done   <= 1'b0;
            pkt_err    <= 1'b0;
            checksum_o <= 8'd0;
            byte_cnt_o <= 4'd0;
        end else begin
            pkt_done <= 1'b0;
            pkt_err  <= 1'b0;

            case (cur_st)
                ST_IDLE: begin
                    if (vld_i && sof_i) begin
                        acc_xor <= data_i;
                        acc_sum <= data_i;
                        cnt_r   <= 4'd1;
                        cur_st  <= eof_i ? ST_FIN : ST_HDR;
                    end else if (vld_i && eof_i) begin
                        cur_st <= ST_ERR;
                    end
                end

                ST_HDR: begin
                    if (vld_i) begin
                        acc_xor <= next_xor;
                        acc_sum <= next_sum;
                        cnt_r   <= cnt_r + 4'd1;
                        if (eof_i) begin
                            cur_st <= ST_FIN;
                        end else if (sof_i) begin
                            cur_st <= ST_ERR;
                        end else begin
                            cur_st <= ST_PAY;
                        end
                    end
                end

                ST_PAY: begin
                    if (vld_i) begin
                        acc_xor <= next_xor;
                        acc_sum <= next_sum;
                        cnt_r   <= cnt_r + 4'd1;
                        if (eof_i || cnt_r == 4'd14) begin
                            cur_st <= ST_FIN;
                        end else if (sof_i) begin
                            cur_st <= ST_ERR;
                        end
                    end
                end

                ST_FIN: begin
                    pkt_done   <= 1'b1;
                    checksum_o <= comb_chk;
                    byte_cnt_o <= cnt_r;
                    cur_st     <= ST_IDLE;
                end

                ST_ERR: begin
                    pkt_err    <= 1'b1;
                    checksum_o <= 8'hFF;
                    byte_cnt_o <= cnt_r;
                    cur_st     <= ST_IDLE;
                end

                default: cur_st <= ST_IDLE;
            endcase
        end
    end
endmodule
