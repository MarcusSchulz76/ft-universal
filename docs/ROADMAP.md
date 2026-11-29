# Roadmap

## Now – build on the existing architecture

- Add motion timeouts and safety checks for the tool machine.
- Run regression tests after the output refresh change, especially for STOP and the watchdog.
- Expand the Python API and model documentation and automate the tests.
- Add sensor abstractions and analog readings as needed.
- Use a Mac or Raspberry Pi as the controller, with Docker as an option.

## Next – original models

- Add more simple Computing models with optical sensors and pulse counting.
- Implement sensor-based motor movement with firmware timeouts and limit switch monitoring. Add EX/EY position control later.
- Start with the 30571 plotter in its original single-interface configuration.
- Optionally extend the plotter to two interfaces and investigate independent connections and synchronized movements.
- Consider PolarFish 2.0 as a future plotter application, with Java, Spring Boot, and Vaadin as one possible architecture.
- Investigate the Centronics Interface 30566, with separate hardware integration and a firmware driver.

## Deferred

Standalone operation, program storage, a virtual machine, and model selection in the firmware are deferred. Running on a Mac or Pi meets current needs. The firmware stays general-purpose and the model logic runs on the host.

Publish to the ftCommunity once examples are stable, the wiring documentation is verified, and licensing is settled. Publication and licensing decisions are outside the scope of this package.
