module transfer_07 (
  input  wire [7:0] base_ptr,
  input  wire [7:0] occupancy,
  input  wire [7:0] transfer_size,
  input  wire [1:0] stride_code,
  input  wire       producer0_enable,
  input  wire       producer1_enable,
  input  wire       consumer_enable,
  input  wire       commit_enable,
  output reg  [7:0] write_offset0,
  output reg  [7:0] write_offset1,
  output reg  [7:0] read_offset,
  output reg  [7:0] next_occupancy,
  output reg        full_flag,
  output reg        wrap_flag,
  output reg        invalid_flag,
  output reg        producer0_ok,
  output reg        producer1_ok
);

  reg [8:0] stride_value;
  reg [8:0] write_sum0;
  reg [8:0] write_sum1;
  reg [8:0] read_sum;
  reg [8:0] occupancy_sum;
  reg [8:0] occupancy_sub;
  reg [8:0] occupancy_work;
  reg [8:0] write_advance;
  reg [8:0] read_advance;
  reg [8:0] combined_advance;
  reg [8:0] base_extended;
  reg       producer0_valid;
  reg       producer1_valid;
  reg       consumer_valid;
  reg       commit_valid;
  reg       producer0_wrap;
  reg       producer1_wrap;
  reg       read_wrap;
  reg       producer0_space;
  reg       producer1_space;
  reg       consumer_data;
  reg [8:0] free_space;

  always @* begin
    stride_value = 9'd0;
    if (stride_code == 2'd0) begin
      stride_value = 9'd1;
    end else if (stride_code == 2'd1) begin
      stride_value = 9'd2;
    end else if (stride_code == 2'd2) begin
      stride_value = 9'd4;
    end else begin
      stride_value = 9'd8;
    end

    base_extended = {1'b0, base_ptr};
    write_advance = stride_value * {1'b0, transfer_size};
    read_advance = {1'b0, transfer_size};
    combined_advance = 9'd0;
    if (producer0_enable) begin
      combined_advance = combined_advance + write_advance;
    end
    if (producer1_enable) begin
      combined_advance = combined_advance + write_advance;
    end

    producer0_valid = producer0_enable;
    producer1_valid = producer1_enable;
    consumer_valid = consumer_enable;
    commit_valid = commit_enable;

    producer0_wrap = 1'b0;
    producer1_wrap = 1'b0;
    read_wrap = 1'b0;
    producer0_space = 1'b0;
    producer1_space = 1'b0;
    consumer_data = 1'b0;

    write_sum0 = base_extended + write_advance;
    write_sum1 = base_extended + write_advance + write_advance;
    read_sum = base_extended + read_advance;

    if (write_sum0 >= 9'd256) begin
      producer0_wrap = 1'b1;
      write_sum0 = write_sum0 - 9'd256;
    end
    if (write_sum1 >= 9'd256) begin
      producer1_wrap = 1'b1;
      write_sum1 = write_sum1 - 9'd256;
    end
    if (read_sum >= 9'd256) begin
      read_wrap = 1'b1;
      read_sum = read_sum - 9'd256;
    end

    free_space = 9'd256 - {1'b0, occupancy};

    if (producer0_enable) begin
      if (write_advance <= free_space) begin
        producer0_space = 1'b1;
      end
    end
    if (producer1_enable) begin
      if (write_advance <= free_space) begin
        producer1_space = 1'b1;
      end
    end
    if (consumer_enable) begin
      if ({1'b0, transfer_size} <= {1'b0, occupancy}) begin
        consumer_data = 1'b1;
      end
    end

    if (producer0_enable && producer1_enable) begin
      if (combined_advance > free_space) begin
        producer0_space = 1'b0;
        producer1_space = 1'b0;
      end
    end

    occupancy_work = {1'b0, occupancy};
    occupancy_sum = occupancy_work + combined_advance;
    occupancy_sub = occupancy_work;
    if (consumer_enable) begin
      if ({1'b0, transfer_size} <= occupancy_sub) begin
        occupancy_sub = occupancy_sub - {1'b0, transfer_size};
      end
    end

    if (commit_enable) begin
      if (producer0_enable && producer1_enable) begin
        if (combined_advance <= free_space) begin
          occupancy_work = occupancy_sub + combined_advance;
        end else begin
          occupancy_work = occupancy_sub;
        end
      end else if (producer0_enable) begin
        if (write_advance <= free_space) begin
          occupancy_work = occupancy_sub + write_advance;
        end else begin
          occupancy_work = occupancy_sub;
        end
      end else if (producer1_enable) begin
        if (write_advance <= free_space) begin
          occupancy_work = occupancy_sub + write_advance;
        end else begin
          occupancy_work = occupancy_sub;
        end
      end else begin
        occupancy_work = occupancy_sub;
      end
    end else begin
      occupancy_work = {1'b0, occupancy};
    end

    if (occupancy_work > 9'd256) begin
      occupancy_work = 9'd256;
    end

    write_offset0 = write_sum0[7:0];
    write_offset1 = write_sum1[7:0];
    read_offset = read_sum[7:0];
    next_occupancy = occupancy_work[7:0];
    full_flag = 1'b0;
    if (occupancy_work == 9'd256) begin
      full_flag = 1'b1;
    end

    wrap_flag = 1'b0;
    if (producer0_enable && producer0_wrap) begin
      wrap_flag = 1'b1;
    end
    if (producer1_enable && producer1_wrap) begin
      wrap_flag = 1'b1;
    end
    if (consumer_enable && read_wrap) begin
      wrap_flag = 1'b1;
    end

    invalid_flag = 1'b0;
    if (producer0_enable && !producer0_space) begin
      invalid_flag = 1'b1;
    end
    if (producer1_enable && !producer1_space) begin
      invalid_flag = 1'b1;
    end
    if (consumer_enable && !consumer_data) begin
      invalid_flag = 1'b1;
    end
    if (commit_enable && !producer0_enable && !producer1_enable && !consumer_enable) begin
      invalid_flag = 1'b1;
    end

    producer0_ok = producer0_enable && producer0_space;
    producer1_ok = producer1_enable && producer1_space;
  end

endmodule
