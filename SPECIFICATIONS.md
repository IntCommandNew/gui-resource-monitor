# GUI Resource Monitor: Specifications

Sources:

- Project page: <https://gdt050579.github.io/python-course-fii/projects_a/15.html>
- General project rules: <https://gdt050579.github.io/python-course-fii/projects.html>

This is a **type A** project. The text below is taken from the course pages; from the general rules, only the grading for type A is included.

## Project phases

### Phase 1: Resource Data Collection

Implement real-time monitoring of system resources.

- Collect CPU, memory, disk, and network usage periodically
- Store timestamps and usage data in memory

**Functional Output:** Application captures live system metrics at regular intervals.

### Phase 2: GUI Design and Real-Time Display

Create GUI to display live resource usage with graphs and statistics.

- Use tkinter or equivalent for layout
- Update graphs dynamically without freezing UI

**Functional Output:** Users can view live CPU, memory, disk, and network usage in real-time.

### Phase 3: Data Storage and Historical Logging

Persist resource metrics to a local database or file for history tracking.

- Store timestamped data efficiently
- Handle large data sets without UI lag

**Functional Output:** Historical resource data is recorded and retrievable for analysis.

### Phase 4: Historical Data Visualization

Enable user to select time intervals to visualize past resource usage.

- Display graphs/statistics for selected intervals
- Support zooming, scrolling, and filtering

**Functional Output:** Users can explore historical resource usage accurately for any interval.

### Phase 5: Exporting Graphs and Reports

Allow users to export graphs as JPEG or PDF files.

- Implement saving of current and historical graphs
- Include labels, legends, and timestamps

**Functional Output:** Graphs and reports can be exported in standard formats with accurate data.

### Phase 6: Testing, Performance Optimization, and Refinement

Add tests, optimize performance, and improve UI/UX.

- Unit/integration tests for data collection, storage, and display
- Optimize refresh rate and memory usage
- Refine GUI layout, error handling, and responsiveness

**Functional Output:** Stable, efficient, and user-friendly resource monitor with complete test coverage.

## Project rules

### Grading (type A)

| Points | Requirements | Presentation deadline |
| --- | --- | --- |
| 30 | Full Functionality, Git Support, Git Phases Updates, PEP documentation | Until week 13 |
| 25 | Full Functionality, Git Support, Git Phases Updates, PEP documentation | Until week 14 |

### Glossary

- **Full Functionality:** Means that every requirement described for the project has to be addressed in its implementation.
- **Git Support:** The project has to be uploaded to a GIT account (github) that is shared with the teaching assistant.
- **Git Phases Updates:** Every phase has to be committed to Git in a separate commit (with a clear name) and should be functional.
- **PEP Documentation:** The entire project has to be documented according to PEP specifications.

### Final observations

Please share your Github project with your teaching assistant starting from week 9. Furthermore, announce your teaching assistant that you are ready to present a project with 1-2 days before the presentation.

We will only grade if the previous described conditions are achieved (e.g. if you chose a project of type A you can only receive either 30 or 25 points - a partial project will NOT BE GRADED). Please keep this in mind when you are choosing the project category.

We encourage you to try to present before the final moment when your type of project can be presented. If during a presentation, we find problems with a project and there is still time until the last moment your project can be presented, you will be able to re-present again (as long as we respect the final week when that project can be presented).

Projects can only be presented to YOUR teaching assistant.

Before the presentation we will ask you to identify yourself (using the camera and an identity act). During the presentation the camera has to be ON.

The grades that you received are not FINAL. In Week 14 - 15 we will check for plagiarism among the submitted project. If this case, the final grade for the lab exam will be adjusted accordingly.
