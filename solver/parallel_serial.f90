module parallel
!Version of the parallelisation without MPI: one process, which updates every
!row, using OpenMP threads only. See parallel_mpi.f90 for the MPI version.

    use vars

    implicit none

    contains

    subroutine parallel_init()
    end subroutine

    subroutine decompose()
        jlo = 1
        jhi = ny
    end subroutine

    subroutine haloswap(array)
        real, intent(inout) :: array(0:nx+1,0:ny+1)
        if (.false.) array(0,0) = 0. !nothing to swap with
    end subroutine

    subroutine gather_rows(array)
        real, intent(inout) :: array(0:nx+1,0:ny+1)
        if (.false.) array(0,0) = 0. !nothing to gather
    end subroutine

    subroutine parallel_finish()
    end subroutine

end module
