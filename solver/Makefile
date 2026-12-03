# `make` builds windtunnel, which uses OpenMP threads only.
# `make mpi` builds windtunnel-mpi, which also splits the grid between MPI
# processes, for running across the nodes of a cluster.
FC = gfortran
MPIFC = mpif90
FFLAGS = -O3 -Wall -fopenmp

sources = windtunnel solver setup navier_stokes poisson getv writetofile getvort get_params
serial_objects = $(addprefix obj/, vars.o parallel.o $(addsuffix .o, $(sources)))
mpi_objects = $(addprefix obj-mpi/, vars.o parallel.o $(addsuffix .o, $(sources)))

windtunnel : $(serial_objects)
	$(FC) $(FFLAGS) $^ -o $@

mpi : windtunnel-mpi

windtunnel-mpi : $(mpi_objects)
	$(MPIFC) $(FFLAGS) $^ -o $@

obj/vars.o : vars.f90
	@mkdir -p obj
	$(FC) $(FFLAGS) -Jobj -c $< -o $@

obj/parallel.o : parallel_serial.f90 obj/vars.o
	$(FC) $(FFLAGS) -Jobj -c $< -o $@

obj/%.o : %.f90 obj/vars.o obj/parallel.o
	$(FC) $(FFLAGS) -Jobj -c $< -o $@

obj-mpi/vars.o : vars.f90
	@mkdir -p obj-mpi
	$(MPIFC) $(FFLAGS) -Jobj-mpi -c $< -o $@

obj-mpi/parallel.o : parallel_mpi.f90 obj-mpi/vars.o
	$(MPIFC) $(FFLAGS) -Jobj-mpi -c $< -o $@

obj-mpi/%.o : %.f90 obj-mpi/vars.o obj-mpi/parallel.o
	$(MPIFC) $(FFLAGS) -Jobj-mpi -c $< -o $@

clean :
	rm -rf obj obj-mpi *.o *.mod windtunnel windtunnel-mpi

.PHONY : mpi clean
