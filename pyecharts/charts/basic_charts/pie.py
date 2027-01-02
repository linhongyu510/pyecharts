from ... import options as opts
from ... import types
from ...charts.chart import Chart, _name_value_items
from ...globals import ChartType


def _dataset_legend_names(dataset, encode):
    """Resolve names in static column-layout pie datasets.

    For dynamic sources, transforms or ambiguous encodings, leave name
    inference to ECharts. Composed charts require explicit legend names for
    those datasets because automatic inference spans all their series.
    """
    source = dataset.get("source")
    if not isinstance(source, (list, tuple)) or dataset.get("transform") is not None:
        return None
    if not source:
        return []
    dimensions = dataset.get("dimensions")
    if dimensions is not None:
        if not isinstance(dimensions, (list, tuple)):
            return None
        if encode is None and any(
            isinstance(dim, dict) and dim.get("type") is not None for dim in dimensions
        ):
            return None
        dimensions = [
            dim.get("name") if isinstance(dim, dict) else dim for dim in dimensions
        ]
    objects = all(isinstance(row, dict) for row in source)
    if objects:
        if dimensions is None:
            dimensions = list(source[0])
        rows = [[row.get(name) for name in dimensions] for row in source]
    elif all(isinstance(row, (list, tuple)) for row in source):
        header = dataset.get("sourceHeader")
        if header is None or header == "auto":
            first = [v for v in source[0][:10] if v is not None and v != "-"]
            header = bool(first) and all(isinstance(v, str) for v in first)
        if header not in (True, False):
            return None
        if header and dimensions is None:
            dimensions = [str(v) if v is not None else "" for v in source[0]]
        start = int(header)
        rows = source[start:]
    else:
        return None
    if not rows:
        return []
    width = len(dimensions) if dimensions is not None else len(rows[0])
    if not width or any(len(row) < width for row in rows):
        return None

    if encode is not None:
        if not isinstance(encode, dict) or "itemName" not in encode:
            return None
        name = encode["itemName"]
        if isinstance(name, (list, tuple)):
            if len(name) != 1:
                return None
            name = name[0]
        if isinstance(name, str):
            if dimensions is None or name not in dimensions:
                return None
            index = dimensions.index(name)
        elif isinstance(name, int) and not isinstance(name, bool):
            index = name
        else:
            return None
    else:
        # The common default is one textual category and numeric value columns.
        # Do not guess for mixed or multi-category sources.
        def textual(value):
            if not isinstance(value, str) or value in ("", "-"):
                return False
            try:
                float(value)
            except ValueError:
                return True
            return False

        candidates = [
            i for i in range(min(width, 5)) if all(textual(row[i]) for row in rows)
        ]
        if len(candidates) != 1:
            return None
        index = candidates[0]
        if objects and "name" in dimensions and dimensions[index] != "name":
            return None
        if not any(
            i != index and isinstance(rows[0][i], (int, float))
            for i in range(min(width, 5))
        ):
            return None
    if not 0 <= index < width:
        return None
    names = [row[index] for row in rows]
    # Avoid drifting from JavaScript conversion of missing/complex values.
    if not all(isinstance(name, str) for name in names):
        return None
    return list(dict.fromkeys(names))


class Pie(Chart):
    """
    <<< Pie >>>

    The pie chart is mainly used to represent the proportion of data of
    different categories in the total. Each radian represents the ratio of
    the number of data points.

    Static column-layout datasets with textual item names generate scoped
    legends. For transformed/dynamic datasets or ambiguous item names,
    standalone and Timeline charts can use ECharts automatic inference;
    specify legend data explicitly when composing them in Grid or Overlap.
    """

    def add(
        self,
        series_name: str,
        data_pair: types.Sequence[types.Union[types.Sequence, opts.PieItem, dict]],
        *,
        color: types.Optional[str] = None,
        color_by: types.Optional[str] = "data",
        is_legend_hover_link: bool = True,
        coordinate_system: types.Optional[str] = None,
        coordinate_system_usage: types.Optional[str] = None,
        coord: types.Union[types.Sequence, types.Numeric, str] = None,
        geo_index: types.Optional[types.Numeric] = None,
        geo_id: types.Optional[types.Numeric] = None,
        calendar_index: types.Optional[types.Numeric] = None,
        calendar_id: types.Optional[types.Numeric] = None,
        matrix_index: types.Optional[types.Numeric] = None,
        matrix_id: types.Optional[types.Numeric] = None,
        selected_mode: types.Union[str, bool] = False,
        selected_offset: types.Numeric = 10,
        radius: types.Optional[types.Sequence] = None,
        center: types.Optional[types.Sequence] = None,
        rosetype: types.Union[str, bool] = None,
        is_clockwise: bool = True,
        start_angle: types.Numeric = 90,
        end_angle: types.Optional[types.Numeric] = None,
        min_angle: types.Numeric = 0,
        min_show_label_angle: types.Numeric = 0,
        is_avoid_label_overlap: bool = True,
        is_still_show_zero_sum: bool = True,
        percent_precision: types.Numeric = 2,
        is_show_empty_circle: bool = True,
        empty_circle_style_opts: types.PieEmptyCircle = opts.PieEmptyCircleStyle(),
        label_opts: types.Label = opts.LabelOpts(),
        label_line_opts: types.PieLabelLine = opts.PieLabelLineOpts(),
        tooltip_opts: types.Tooltip = None,
        itemstyle_opts: types.ItemStyle = None,
        emphasis_opts: types.Emphasis = None,
        encode: types.Union[types.JSFunc, dict, None] = None,
        markpoint_opts: types.MarkPoint = None,
        markline_opts: types.MarkLine = None,
        markarea_opts: types.MarkArea = None,
    ):
        if self.options.get("dataset") is not None:
            data = None
            if not self._has_explicit_legend_data:
                names = _dataset_legend_names(self.options["dataset"][0], encode)
                if names is None:
                    self._use_auto_legend()
                elif "data" in self.options["legend"][0]:
                    self._extend_unique_legend(names)
        else:
            data = _name_value_items(data_pair)
            names = [item.get("name") for item in data]
            self._extend_unique_legend(name for name in names if name is not None)

        if not radius:
            radius = ["0%", "75%"]
        if not center:
            center = ["50%", "50%"]

        self._append_color(color)
        self.options.get("series").append(
            {
                "type": ChartType.PIE,
                "name": series_name,
                "colorBy": color_by,
                "legendHoverLink": is_legend_hover_link,
                "coordinateSystem": coordinate_system,
                "coordinateSystemUsage": coordinate_system_usage,
                "coord": coord,
                "geoIndex": geo_index,
                "geoId": geo_id,
                "calendarIndex": calendar_index,
                "calendarId": calendar_id,
                "matrixIndex": matrix_index,
                "matrixId": matrix_id,
                "selectedMode": selected_mode,
                "selectedOffset": selected_offset,
                "clockwise": is_clockwise,
                "startAngle": start_angle,
                "endAngle": end_angle,
                "minAngle": min_angle,
                "minShowLabelAngle": min_show_label_angle,
                "avoidLabelOverlap": is_avoid_label_overlap,
                "stillShowZeroSum": is_still_show_zero_sum,
                "percentPrecision": percent_precision,
                "showEmptyCircle": is_show_empty_circle,
                "emptyCircleStyle": empty_circle_style_opts,
                "data": data,
                "radius": radius,
                "center": center,
                "roseType": rosetype,
                "label": label_opts,
                "labelLine": label_line_opts,
                "tooltip": tooltip_opts,
                "itemStyle": itemstyle_opts,
                "emphasis": emphasis_opts,
                "encode": encode,
                "markPoint": markpoint_opts,
                "markLine": markline_opts,
                "markArea": markarea_opts,
            }
        )
        return self
