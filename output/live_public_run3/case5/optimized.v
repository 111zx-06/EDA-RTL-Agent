`timescale 1ns/1ns

module verified_accu(
    input               clk         ,   
    input               rst_n       ,
    input       [7:0]   data_in     ,
    input               valid_in     ,
 
    output  reg         valid_out     ,
    output  reg [9:0]   data_out
);
    
   reg [1:0] count;
   wire add_cnt;
   wire ready_add;
   wire end_cnt;

   assign add_cnt = ready_add;
   assign end_cnt = ready_add && (count == 'd3);
   
   //count
   always @(posedge clk or negedge rst_n) begin
       if(!rst_n) begin
          count <= 0;
       end
       else if(end_cnt) begin
          count <= 0;
       end
       else if(add_cnt) begin
          count <= count + 1;
       end
   end

   // Single accumulator with carry-select precompute
   wire [9:0] acc_next;
   wire [9:0] acc_sel;
   wire [9:0] acc_plus_data;
   wire [9:0] acc_plus_data_sel;
   
   // Carry-select: precompute both carry-in=0 and carry-in=1 for 4-bit chunks
   wire [9:0] sum_c0, sum_c1;
   wire [3:0] g0, p0, g1, p1;
   wire [3:0] g2, p2;
   wire c4, c8;
   
   // Chunk 0: bits [3:0]
   assign g0[0] = data_out[0] & data_in[0];
   assign p0[0] = data_out[0] | data_in[0];
   assign g0[1] = data_out[1] & data_in[1];
   assign p0[1] = data_out[1] | data_in[1];
   assign g0[2] = data_out[2] & data_in[2];
   assign p0[2] = data_out[2] | data_in[2];
   assign g0[3] = data_out[3] & data_in[3];
   assign p0[3] = data_out[3] | data_in[3];
   
   // Chunk 1: bits [7:4]
   assign g1[0] = data_out[4] & data_in[4];
   assign p1[0] = data_out[4] | data_in[4];
   assign g1[1] = data_out[5] & data_in[5];
   assign p1[1] = data_out[5] | data_in[5];
   assign g1[2] = data_out[6] & data_in[6];
   assign p1[2] = data_out[6] | data_in[6];
   assign g1[3] = data_out[7] & data_in[7];
   assign p1[3] = data_out[7] | data_in[7];
   
   // Chunk 2: bits [9:8]
   assign g2[0] = data_out[8] & 1'b0;
   assign p2[0] = data_out[8] | 1'b0;
   assign g2[1] = data_out[9] & 1'b0;
   assign p2[1] = data_out[9] | 1'b0;
   
   // Group propagate for chunk 0
   wire G0, P0;
   assign G0 = g0[3] | (p0[3] & g0[2]) | (p0[3] & p0[2] & g0[1]) | (p0[3] & p0[2] & p0[1] & g0[0]);
   assign P0 = p0[3] & p0[2] & p0[1] & p0[0];
   
   // Carry into chunk 1
   assign c4 = G0;
   
   // Sum bits [3:0] with carry-in 0
   assign sum_c0[0] = data_out[0] ^ data_in[0];
   assign sum_c0[1] = data_out[1] ^ data_in[1] ^ g0[0];
   assign sum_c0[2] = data_out[2] ^ data_in[2] ^ (g0[1] | (p0[1] & g0[0]));
   assign sum_c0[3] = data_out[3] ^ data_in[3] ^ (g0[2] | (p0[2] & g0[1]) | (p0[2] & p0[1] & g0[0]));
   
   // Sum bits [7:4] with carry-in 0 and carry-in 1
   wire [3:0] sum1_c0, sum1_c1;
   assign sum1_c0[0] = data_out[4] ^ data_in[4];
   assign sum1_c0[1] = data_out[5] ^ data_in[5] ^ g1[0];
   assign sum1_c0[2] = data_out[6] ^ data_in[6] ^ (g1[1] | (p1[1] & g1[0]));
   assign sum1_c0[3] = data_out[7] ^ data_in[7] ^ (g1[2] | (p1[2] & g1[1]) | (p1[2] & p1[1] & g1[0]));
   
   assign sum1_c1[0] = data_out[4] ^ data_in[4] ^ 1'b1;
   assign sum1_c1[1] = data_out[5] ^ data_in[5] ^ (g1[0] | p1[0]);
   assign sum1_c1[2] = data_out[6] ^ data_in[6] ^ (g1[1] | (p1[1] & g1[0]) | (p1[1] & p1[0]));
   assign sum1_c1[3] = data_out[7] ^ data_in[7] ^ (g1[2] | (p1[2] & g1[1]) | (p1[2] & p1[1] & g1[0]) | (p1[2] & p1[1] & p1[0]));
   
   // Group propagate for chunk 1
   wire G1, P1;
   assign G1 = g1[3] | (p1[3] & g1[2]) | (p1[3] & p1[2] & g1[1]) | (p1[3] & p1[2] & p1[1] & g1[0]);
   assign P1 = p1[3] & p1[2] & p1[1] & p1[0];
   
   // Carry into chunk 2
   assign c8 = G1 | (P1 & c4);
   
   // Sum bits [9:8] with carry-in 0 and carry-in 1
   wire [1:0] sum2_c0, sum2_c1;
   assign sum2_c0[0] = data_out[8] ^ 1'b0;
   assign sum2_c0[1] = data_out[9] ^ 1'b0 ^ g2[0];
   
   assign sum2_c1[0] = data_out[8] ^ 1'b0 ^ 1'b1;
   assign sum2_c1[1] = data_out[9] ^ 1'b0 ^ (g2[0] | p2[0]);
   
   // Select chunk 1 sum based on c4
   assign acc_plus_data[3:0] = sum_c0;
   assign acc_plus_data[7:4] = c4 ? sum1_c1 : sum1_c0;
   assign acc_plus_data[9:8] = c8 ? sum2_c1 : sum2_c0;
   
   // Select between data_in (first beat) and accumulated sum
   assign acc_next = (add_cnt && count == 0) ? {{2{1'b0}}, data_in} : acc_plus_data;
   
   // Single accumulator register
   always @(posedge clk or negedge rst_n) begin
      if(!rst_n) begin
        data_out <= 0;
      end
      else if (add_cnt) begin
          data_out <= acc_next;
      end
   end

   //ready_add
   assign ready_add = !valid_out | valid_in;

   //valid_out
   always @(posedge clk or negedge rst_n) begin
       if(!rst_n) begin
           valid_out <= 0;
       end
       else if(end_cnt) begin
           valid_out <= 1;
       end
       else begin
           valid_out <= 0;
       end
   end  
     
endmodule
