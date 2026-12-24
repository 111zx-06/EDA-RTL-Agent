`timescale 1ns/1ns

module verified_accu(
    input               clk         ,   
    input               rst_n       ,
    input       [7:0]   data_in     ,
    input               valid_in     ,
 
    output  reg         valid_out     ,
    output  reg [9:0]   data_out
);
    
   reg  [1:0] count;
   wire       add_cnt;
   wire       ready_add;
   wire       end_cnt;
   wire [9:0] data_in_ext;
   wire [9:0] acc_next;

   assign data_in_ext = {2'b00, data_in};

   assign ready_add = !valid_out | valid_in;
   assign add_cnt   = ready_add;
   assign end_cnt   = ready_add && (count == 2'd3);

   // Shared accumulator next-value: first beat loads data_in, later beats accumulate.
   assign acc_next = (count == 2'd0) ? data_in_ext : (data_out + data_in_ext);

   // count
   always @(posedge clk or negedge rst_n) begin
       if(!rst_n) begin
          count <= 2'd0;
       end
       else if(end_cnt) begin
          count <= 2'd0;
       end
       else if(add_cnt) begin
          count <= count + 2'd1;
       end
   end

   // data_out (single accumulator register)
   always @(posedge clk or negedge rst_n) begin
      if(!rst_n) begin
        data_out <= 10'd0;
      end
      else if (add_cnt) begin
        data_out <= acc_next;
      end
   end

   // valid_out
   always @(posedge clk or negedge rst_n) begin
       if(!rst_n) begin
           valid_out <= 1'b0;
       end
       else if(end_cnt) begin
           valid_out <= 1'b1;
       end
       else begin
           valid_out <= 1'b0;
       end
   end  
     
endmodule
