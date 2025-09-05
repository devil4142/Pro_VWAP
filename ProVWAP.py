// This Pine Script® code is subject to the terms of the Mozilla Public License 2.0 at https://mozilla.org/MPL/2.0/
// © ajaykumarmattigunta

//@version=6
indicator("Professional VWAP Volume Strategy with SuperTrend", shorttitle="PRO-VWAP-ST", overlay=true)

// ===== INPUT PARAMETERS =====
// Volume Parameters
ma_length = input.int(21, "Volume MA Length", minval=1, group="Volume Settings")
volume_threshold = input.float(1.5, "Volume Threshold", minval=1.0, step=0.1, group="Volume Settings")

// VWAP Parameters
vwap_ma_length = input.int(50, "VWAP MA Length", minval=1, group="VWAP Settings")
show_vwap = input.bool(true, "Show VWAP", group="VWAP Settings")

// SuperTrend Parameters
st_length = input.int(14, "SuperTrend ATR Length", minval=1, group="SuperTrend Settings")
st_factor = input.float(2.0, "SuperTrend Factor", minval=0.1, step=0.1, group="SuperTrend Settings")
show_supertrend = input.bool(true, "Show SuperTrend", group="SuperTrend Settings")

// Risk Management
stop_loss_pct = input.float(2.0, "Stop Loss %", minval=0.1, step=0.1, group="Risk Management")
take_profit_pct = input.float(4.0, "Take Profit %", minval=0.1, step=0.1, group="Risk Management")
trailing_stop = input.bool(true, "Use Trailing Stop", group="Risk Management")
max_position_bars = input.int(100, "Max Position Bars", minval=10, group="Risk Management")

// Signal Settings
show_signals = input.bool(true, "Show Signals", group="Signal Settings")
show_info_table = input.bool(true, "Show Info Table", group="Signal Settings")

// ===== CALCULATIONS =====
// VWAP Calculations
vwap_value = ta.vwap(hlc3)
vwap_ma = ta.sma(vwap_value, vwap_ma_length)

// Volume Analysis
volume_ma = ta.sma(volume, ma_length)
volume_ratio = volume / math.max(1.0, volume_ma)

buy_volume = close > open ? volume : 0.0
sell_volume = close < open ? volume : 0.0
total_volume = buy_volume + sell_volume

buy_pressure = total_volume > 0 ? buy_volume / total_volume : 0.0
sell_pressure = total_volume > 0 ? sell_volume / total_volume : 0.0
volume_imbalance = total_volume > 0 ? (buy_volume - sell_volume) / total_volume : 0.0

// ===== SuperTrend (robust implementation) =====
atr = ta.atr(st_length)
upperBasic = hl2 + st_factor * atr
lowerBasic = hl2 - st_factor * atr

var float finalUpper = na
var float finalLower = na

finalUpper := na(finalUpper[1]) ? upperBasic : (upperBasic < finalUpper[1] or close[1] > finalUpper[1] ? upperBasic : finalUpper[1])
finalLower := na(finalLower[1]) ? lowerBasic : (lowerBasic > finalLower[1] or close[1] < finalLower[1] ? lowerBasic : finalLower[1])

var int dir = 1
dir := nz(dir[1], 1)
if not na(finalUpper[1]) and close > finalUpper[1]
    dir := 1
else if not na(finalLower[1]) and close < finalLower[1]
    dir := -1

supertrend = dir == 1 ? finalLower : finalUpper
st_bullish = dir == 1
st_bearish = dir == -1

// Additional Confirmations
rsi_length = input.int(14, "RSI Length", minval=1, group="Momentum Settings")
rsi_value = ta.rsi(close, rsi_length)
rsi_bullish = rsi_value > 50
rsi_bearish = rsi_value < 50

price_above_vwap_ma = close > vwap_ma
price_below_vwap_ma = close < vwap_ma

// ===== SIGNAL GENERATION =====
strong_buy_condition =
     close > vwap_value and
     volume_ratio >= volume_threshold and
     buy_pressure > 0.6 and
     st_bullish and
     rsi_bullish and
     price_above_vwap_ma and
     volume_imbalance > 0.2

strong_sell_condition =
     close < vwap_value and
     volume_ratio >= volume_threshold and
     sell_pressure > 0.6 and
     st_bearish and
     rsi_bearish and
     price_below_vwap_ma and
     volume_imbalance < -0.2

// ===== POSITION MANAGEMENT =====
var float entry_price = na
var int bars_in_trade = 0
var string current_position = "none"
var float stop_loss_level = na
var float take_profit_level = na

// Entry Logic
if strong_buy_condition and current_position != "long"
    entry_price := close
    current_position := "long"
    bars_in_trade := 0
    stop_loss_level := close * (1 - stop_loss_pct / 100.0)
    take_profit_level := close * (1 + take_profit_pct / 100.0)

if strong_sell_condition and current_position != "short"
    entry_price := close
    current_position := "short"
    bars_in_trade := 0
    stop_loss_level := close * (1 + stop_loss_pct / 100.0)
    take_profit_level := close * (1 - take_profit_pct / 100.0)

// Trailing Stops
if current_position == "long" and trailing_stop and not na(stop_loss_level)
    stop_loss_level := math.max(stop_loss_level, close * (1 - stop_loss_pct / 100.0))

if current_position == "short" and trailing_stop and not na(stop_loss_level)
    stop_loss_level := math.min(stop_loss_level, close * (1 + stop_loss_pct / 100.0))

// Exit Conditions
exit_long = current_position == "long" and (not na(stop_loss_level) and (close <= stop_loss_level or close >= take_profit_level) or bars_in_trade >= max_position_bars)
exit_short = current_position == "short" and (not na(stop_loss_level) and (close >= stop_loss_level or close <= take_profit_level) or bars_in_trade >= max_position_bars)

// Update Position
if current_position != "none"
    bars_in_trade := bars_in_trade + 1

if exit_long or exit_short
    current_position := "none"
    entry_price := na
    stop_loss_level := na
    take_profit_level := na
    bars_in_trade := 0

// Final Signals
buy_signal = strong_buy_condition and current_position != "long"
sell_signal = strong_sell_condition and current_position != "short"
exit_signal = exit_long or exit_short

// ===== PLOTTING =====
// VWAP Plot
plot(series = show_vwap ? vwap_value : na, title = "VWAP", color = color.rgb(0, 120, 255), linewidth = 2)
plot(series = show_vwap ? vwap_ma : na, title = "VWAP MA", color = color.rgb(180, 100, 255), linewidth = 1)

// SuperTrend Plot
plot(series = show_supertrend ? supertrend : na, title = "SuperTrend", color = st_bullish ? color.green : color.red, linewidth = 2)

// Signal Plots (use named args for clarity)
plotshape(series = buy_signal and show_signals, title = "Buy Signal", style = shape.triangleup, location = location.belowbar, color = color.green, size = size.normal, text = "BUY", textcolor = color.white)
plotshape(series = sell_signal and show_signals, title = "Sell Signal", style = shape.triangledown, location = location.abovebar, color = color.red, size = size.normal, text = "SELL", textcolor = color.white)
plotshape(series = exit_signal and show_signals, title = "Exit Signal", style = shape.xcross, location = location.abovebar, color = color.orange, size = size.normal, text = "EXIT", textcolor = color.white)

// Stop Levels
plot(series = current_position == "long" ? stop_loss_level : na, title = "Stop Loss", color = color.red, linewidth = 1, style = plot.style_linebr)
plot(series = current_position == "long" ? take_profit_level : na, title = "Take Profit", color = color.green, linewidth = 1, style = plot.style_linebr)
plot(series = current_position == "short" ? stop_loss_level : na, title = "Stop Loss Short", color = color.red, linewidth = 1, style = plot.style_linebr)
plot(series = current_position == "short" ? take_profit_level : na, title = "Take Profit Short", color = color.green, linewidth = 1, style = plot.style_linebr)

// ===== HELPER: table row function and table init =====
f_create_table_row(_table, _row, _label, _value, _value_color) =>
    bg_color = _row % 2 == 0 ? color.new(color.rgb(58,58,58), 70) : color.new(color.rgb(45,45,45), 70)
    table.cell(_table, 0, _row, _label, text_color = color.white, bgcolor = bg_color, text_size = size.small)
    table.cell(_table, 1, _row, _value, text_color = color.white, bgcolor = _value_color, text_size = size.small)

// Create table once (will be reused)
var table info_table = table.new(position.top_right, 2, 11, bgcolor = color.new(color.rgb(45,45,45), 95), border_width = 1, border_color = color.gray)

// ===== INFORMATION TABLE =====
if barstate.islast and show_info_table
    // Header
    table.cell(info_table, 0, 0, "PRO VWAP STRATEGY", text_color = color.white, bgcolor = color.blue, text_size = size.small)
    table.cell(info_table, 1, 0, "STATUS", text_color = color.white, bgcolor = color.blue, text_size = size.small)

    // Metrics (using helper)
    f_create_table_row(info_table, 1, "Price vs VWAP", close > vwap_value ? "ABOVE ↑" : "BELOW ↓", close > vwap_value ? color.green : color.red)
    f_create_table_row(info_table, 2, "SuperTrend", st_bullish ? "BULLISH 🐂" : "BEARISH 🐻", st_bullish ? color.green : color.red)
    f_create_table_row(info_table, 3, "Volume Ratio", str.format("{0,number,#.##}x", volume_ratio), volume_ratio > volume_threshold ? color.green : color.orange)
    f_create_table_row(info_table, 4, "Buy Pressure", str.format("{0,number,#}%", buy_pressure * 100), buy_pressure > 0.6 ? color.green : color.orange)
    f_create_table_row(info_table, 5, "RSI", str.format("{0,number,#}", rsi_value), rsi_value > 50 ? color.green : color.red)
    f_create_table_row(info_table, 6, "Current Position", current_position, current_position == "long" ? color.green : current_position == "short" ? color.red : color.gray)
    f_create_table_row(info_table, 7, "Entry Price", na(entry_price) ? "N/A" : str.format("{0,number,#.##}", entry_price), color.blue)
    f_create_table_row(info_table, 8, "Risk/Reward", str.format("{0}:{1}", stop_loss_pct, take_profit_pct), color.purple)
    f_create_table_row(info_table, 9, "Bars in Trade", str.format("{0}", bars_in_trade), bars_in_trade > max_position_bars * 0.8 ? color.orange : color.blue)
    f_create_table_row(info_table, 10, "Signal Strength", str.format("{0}%", math.round((volume_ratio + math.abs(volume_imbalance)) * 50)), color.yellow)

// ===== ALERTS =====
alertcondition(buy_signal,  "Buy Signal Alert",  "PRO VWAP Buy Signal - Strong bullish setup")
alertcondition(sell_signal, "Sell Signal Alert", "PRO VWAP Sell Signal - Strong bearish setup")
alertcondition(exit_signal, "Exit Signal Alert", "PRO VWAP Exit Signal - Close position")

// ===== BACKGROUND COLOR =====
bgcolor(buy_signal ? color.new(color.green, 90) : sell_signal ? color.new(color.red, 90) : na, title = "Signal Background")
