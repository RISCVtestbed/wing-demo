module parallel
!MPI version of the parallelisation, based on Wee Archie's parallel.f90.
!
!The grid is split into horizontal strips, one for each rank, and each rank
!updates only its own rows (jlo to jhi). Every rank holds the whole grid, so the
!setup is done everywhere and only the rows next to each strip (the halos) need
!to be swapped. At the end the strips are gathered on rank 0, which writes the
!output. Within a rank, OpenMP threads share the rows as before; only the master
!thread calls MPI.

    use mpi
    use vars

    implicit none

    integer :: up, down !ranks owning the rows above and below this rank's strip
    integer, allocatable :: counts(:), displs(:) !for gathering strips on rank 0

    contains

    subroutine parallel_init()
        integer :: provided, ierr

        call MPI_Init_thread(MPI_THREAD_FUNNELED, provided, ierr)
        call MPI_Comm_rank(MPI_COMM_WORLD, rank, ierr)
        call MPI_Comm_size(MPI_COMM_WORLD, nranks, ierr)

        if (rank .eq. 0 .and. provided .lt. MPI_THREAD_FUNNELED) then
            print*, "WARNING: MPI does not support threads, so use one OpenMP thread per process"
        endif
    end subroutine


    subroutine decompose()
    !share the rows out as evenly as possible. Each rank needs at least two rows,
    !as the boundary conditions use the two rows nearest the edge.
        integer :: r, rows, extra, ierr
        integer, allocatable :: lo(:), hi(:)

        rows = ny/nranks
        extra = mod(ny, nranks)
        if (rows .lt. 2) then
            if (rank .eq. 0) print*, "Error: too many processes for a grid with ny =", ny
            call MPI_Abort(MPI_COMM_WORLD, 1, ierr)
        endif

        allocate(lo(0:nranks-1), hi(0:nranks-1), counts(0:nranks-1), displs(0:nranks-1))
        do r=0,nranks-1
            lo(r) = r*rows + min(r, extra) + 1
            hi(r) = lo(r) + rows - 1
            if (r .lt. extra) hi(r) = hi(r) + 1
        enddo
        jlo = lo(rank)
        jhi = hi(rank)

        !the first and last strips also carry the boundary rows 0 and ny+1
        lo(0) = 0
        hi(nranks-1) = ny+1
        counts = (hi-lo+1)*(nx+2)
        displs = lo*(nx+2)

        down = rank-1
        up = rank+1
        if (rank .eq. 0) down = MPI_PROC_NULL
        if (rank .eq. nranks-1) up = MPI_PROC_NULL

        if (rank .eq. 0) then
            print*, "Running on", nranks, " MPI processes"
            print*, "Rows on each process:", rows, " to", rows+min(extra,1)
        endif
    end subroutine


    subroutine haloswap(array)
    !swaps the rows next to this rank's strip with its neighbours. Can be called
    !inside or outside an OpenMP parallel region.
        real :: array(0:nx+1,0:ny+1)
        integer :: ierr

        !$OMP BARRIER
        !$OMP MASTER
        !send top, receive bottom
        call MPI_Sendrecv(array(0,jhi), nx+2, MPI_REAL, up, 1, &
                          array(0,jlo-1), nx+2, MPI_REAL, down, 1, MPI_COMM_WORLD, MPI_STATUS_IGNORE, ierr)
        !send bottom, receive top
        call MPI_Sendrecv(array(0,jlo), nx+2, MPI_REAL, down, 0, &
                          array(0,jhi+1), nx+2, MPI_REAL, up, 0, MPI_COMM_WORLD, MPI_STATUS_IGNORE, ierr)
        !$OMP END MASTER
        !$OMP BARRIER
    end subroutine


    subroutine gather_rows(array)
    !collects every rank's strip of array on rank 0
        real :: array(0:nx+1,0:ny+1)
        integer :: ierr

        if (rank .eq. 0) then
            call MPI_Gatherv(MPI_IN_PLACE, 0, MPI_REAL, &
                             array, counts, displs, MPI_REAL, 0, MPI_COMM_WORLD, ierr)
        else
            call MPI_Gatherv(array(0,displs(rank)/(nx+2)), counts(rank), MPI_REAL, &
                             array, counts, displs, MPI_REAL, 0, MPI_COMM_WORLD, ierr)
        endif
    end subroutine


    subroutine parallel_finish()
        integer :: ierr
        call MPI_Finalize(ierr)
    end subroutine

end module
